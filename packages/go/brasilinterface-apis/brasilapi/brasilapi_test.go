package brasilapi_test

import (
	"context"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"testing"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/brasilapi"
)

const (
	cnpjPath = "/api/cnpj/v1/50926201000192"
	cnpjBody = `{"cnpj":"50926201000192","razao_social":"BANCO DO BRASIL SA","nome_fantasia":"",` +
		`"descricao_situacao_cadastral":"ATIVA","data_inicio_atividade":"1966-08-01",` +
		`"municipio":"BRASILIA","uf":"DF","cep":"70040912"}`
	dddPath   = "/api/ddd/v1/11"
	banksPath = "/api/banks/v1"
	holPath   = "/api/feriados/v1/2026"
	fipePath  = "/api/fipe/marcas/v1"
	isbnPath  = "/api/isbn/v1/9788535902778"
	ncmPath   = "/api/ncm/v1/84713012"
	pixPath   = "/api/pix/v1/participants"
	regPath   = "/api/registrobr/v1/exemplo.com.br"
	ratesPath = "/api/taxas/v1"
	cptecPath = "/api/cptec/v1/clima/previsao/244"
	nullBody  = "null"
	emptyList = "[]"
)

// reply is one canned answer.
type reply struct {
	status int
	body   string
}

// serve answers each request URI from routes; any other URI is a test failure. It returns the option that points
// a call at the server.
func serve(t *testing.T, routes map[string]reply) apis.Option {
	t.Helper()
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		rep, ok := routes[r.URL.RequestURI()]
		if !ok {
			t.Errorf("unexpected request %s", r.URL.RequestURI())
			rep = reply{status: 599}
		}
		w.WriteHeader(rep.status)
		_, _ = io.WriteString(w, rep.body)
	}))
	t.Cleanup(s.Close)
	return apis.WithBaseUrl(s.URL)
}

// one is a route to a 200 reply with body.
func one(path, body string) map[string]reply {
	return map[string]reply{path: {status: 200, body: body}}
}

// wantKind fails unless err is an *apis.Error of kind k.
func wantKind(t *testing.T, err error, k apis.Kind) {
	t.Helper()
	var e *apis.Error
	if !errors.As(err, &e) || e.Kind != k {
		t.Fatalf("err = %v; want kind %s", err, k)
	}
}

// wantRefusal fails unless err is invalid_argument or invalid_input for field and rule, as the kind says.
func wantRefusal(t *testing.T, err error, k apis.Kind, field, rule string) {
	t.Helper()
	wantKind(t, err, k)
	var e *apis.Error
	_ = errors.As(err, &e)
	if e.Field != field || e.Rule != rule {
		t.Fatalf("field %q rule %q; want %q %q", e.Field, e.Rule, field, rule)
	}
}

func TestCnpj(t *testing.T) {
	t.Parallel()
	got, err := brasilapi.Cnpj(context.Background(), " 50.926.201/0001-92 ",
		serve(t, one(cnpjPath, cnpjBody)))
	if err != nil {
		t.Fatal(err)
	}
	if got.Cnpj != "50926201000192" || got.LegalName != "BANCO DO BRASIL SA" || got.TradeName != "" ||
		got.OpenedOn == nil || *got.OpenedOn != "1966-08-01" || got.ZipCode != "70040912" {
		t.Errorf("Cnpj = %+v", got)
	}
	_, err = brasilapi.Cnpj(context.Background(), "50926201000192",
		serve(t, one(cnpjPath, `{"cnpj":"50926201000192","razao_social":"X","nome_fantasia":"",`+
			`"descricao_situacao_cadastral":"ATIVA","data_inicio_atividade":null,"municipio":"","uf":"",`+
			`"cep":"70040912"}`)))
	if err != nil {
		t.Errorf("null opening date: %v", err)
	}
	_, err = brasilapi.Cnpj(context.Background(), "0000000000A100")
	wantRefusal(t, err, apis.KindInvalidArgument, "cnpj", "brasilApi.R3")
	_, err = brasilapi.Cnpj(context.Background(), "50926201000192",
		serve(t, map[string]reply{cnpjPath: {status: 400}}))
	wantRefusal(t, err, apis.KindInvalidInput, "cnpj", "brasilApi.R3")
	_, err = brasilapi.Cnpj(context.Background(), "50926201000192",
		serve(t, map[string]reply{cnpjPath: {status: 404}}))
	wantKind(t, err, apis.KindNotFound)
	_, err = brasilapi.Cnpj(context.Background(), "50926201000192", serve(t, one(cnpjPath, "{}")))
	wantKind(t, err, apis.KindUpstream)
	_, err = brasilapi.Cnpj(context.Background(), "50926201000192",
		serve(t, one(cnpjPath, `{"cnpj":"50926201000192","razao_social":"X","nome_fantasia":"",`+
			`"descricao_situacao_cadastral":"ATIVA","data_inicio_atividade":1,`+
			`"municipio":"","uf":"","cep":"70040912"}`)))
	wantKind(t, err, apis.KindUpstream)
}

func TestTextThatIsNotValidUTF8IsInvalidInputBeforeAnyRequest(t *testing.T) {
	t.Parallel()
	_, err := brasilapi.Cnpj(context.Background(), "\xff50926201000192")
	wantRefusal(t, err, apis.KindInvalidInput, "cnpj", "C-NORM-1")
	_, err = brasilapi.Ddd(context.Background(), "\xc3")
	wantRefusal(t, err, apis.KindInvalidInput, "ddd", "C-NORM-1")
	_, err = brasilapi.RegistroBrAvailability(context.Background(), "exemplo\x80.br")
	wantRefusal(t, err, apis.KindInvalidInput, "domain", "C-NORM-1")
}

func TestCnpjZipCodeOfTheWrongLengthIsUpstream(t *testing.T) {
	t.Parallel()
	body := `{"cnpj":"50926201000192","razao_social":"X","nome_fantasia":"",` +
		`"descricao_situacao_cadastral":"ATIVA","data_inicio_atividade":null,"municipio":"B","uf":"DF","cep":"1234567"}`
	_, err := brasilapi.Cnpj(context.Background(), "50926201000192", serve(t, one(cnpjPath, body)))
	wantKind(t, err, apis.KindUpstream)
}

func TestBanks(t *testing.T) {
	t.Parallel()
	body := `[{"ispb":"60746948","name":"BCO C6","code":336,"fullName":"Banco C6 S.A."},` +
		`{"ispb":"00000000","name":"BCO DO BRASIL S.A.","code":null,"fullName":"Banco do Brasil S.A."}]`
	got, err := brasilapi.Banks(context.Background(), serve(t, one(banksPath, body)))
	if err != nil {
		t.Fatal(err)
	}
	if len(got) != 2 || got[0].Ispb != "00000000" || got[0].Code != nil || *got[1].Code != 336 {
		t.Errorf("Banks = %+v; want by ISPB, with a nil code for the one without", got)
	}
	empty, err := brasilapi.Banks(context.Background(), serve(t, one(banksPath, emptyList)))
	if err != nil || empty == nil || len(empty) != 0 {
		t.Errorf("empty Banks = %v, %v; want an empty non-nil list", empty, err)
	}
	_, err = brasilapi.Banks(context.Background(), serve(t, one(banksPath, nullBody)))
	wantKind(t, err, apis.KindUpstream)
	_, err = brasilapi.Banks(context.Background(), serve(t, one(banksPath, `[{"ispb":"1"}]`)))
	wantKind(t, err, apis.KindUpstream)
}

func TestDdd(t *testing.T) {
	t.Parallel()
	got, err := brasilapi.Ddd(context.Background(), " 11 ", serve(t,
		one(dddPath, `{"state":"SP","cities":["SAO PAULO","EMBU"]}`)))
	if err != nil || got == nil || got.State != "SP" || len(got.Cities) != 2 || got.Cities[0] != "SAO PAULO" {
		t.Errorf("Ddd = %+v, %v", got, err)
	}
	none, err := brasilapi.Ddd(context.Background(), "10", serve(t, map[string]reply{
		"/api/ddd/v1/10": {status: 404},
	}))
	if err != nil || none != nil {
		t.Errorf("Ddd for 404 = %v, %v; want nil, nil", none, err)
	}
	_, err = brasilapi.Ddd(context.Background(), "1")
	wantRefusal(t, err, apis.KindInvalidArgument, "ddd", "brasilApi.R6")
	_, err = brasilapi.Ddd(context.Background(), "00", serve(t, map[string]reply{
		"/api/ddd/v1/00": {status: 400},
	}))
	wantRefusal(t, err, apis.KindInvalidInput, "ddd", "brasilApi.R6")
	_, err = brasilapi.Ddd(context.Background(), "11", serve(t, one(dddPath, `{"state":"SP","cities":null}`)))
	wantKind(t, err, apis.KindUpstream)
	_, err = brasilapi.Ddd(context.Background(), "11", serve(t, one(dddPath, `{"state":"SP","cities":["EMBU",null]}`)))
	wantKind(t, err, apis.KindUpstream)
	_, err = brasilapi.Ddd(context.Background(), "11", serve(t, one(dddPath, `not json`)))
	wantKind(t, err, apis.KindUpstream)
}

func TestHolidays(t *testing.T) {
	t.Parallel()
	body := `[{"date":"2026-04-03","name":"Sexta-feira Santa","type":"national"},` +
		`{"date":"2026-01-01","name":"Confraternização mundial","type":"national"},` +
		`{"date":"2026-01-01","name":"Ano Novo","type":"national"}]`
	got, err := brasilapi.Holidays(context.Background(), 2026, serve(t, one(holPath, body)))
	if err != nil {
		t.Fatal(err)
	}
	if len(got) != 3 || got[0].Name != "Ano Novo" || got[1].Name != "Confraternização mundial" ||
		got[2].Category != "national" {
		t.Errorf("Holidays = %+v; want by date, then by name", got)
	}
	for _, year := range []int64{1899, 2200} {
		_, err := brasilapi.Holidays(context.Background(), year)
		wantRefusal(t, err, apis.KindInvalidArgument, "year", "brasilApi.R8")
	}
	_, err = brasilapi.Holidays(context.Background(), 2199, serve(t, one("/api/feriados/v1/2199", emptyList)))
	if err != nil {
		t.Errorf("2199 is in range: %v", err)
	}
	_, err = brasilapi.Holidays(context.Background(), 2026, serve(t, one(holPath, `[{"date":"2026-01-01"}]`)))
	wantKind(t, err, apis.KindUpstream)
	_, err = brasilapi.Holidays(context.Background(), 2026, serve(t, map[string]reply{holPath: {status: 404}}))
	wantKind(t, err, apis.KindNotFound)
}

func TestFipe(t *testing.T) {
	t.Parallel()
	brands, err := brasilapi.Fipe(context.Background(), serve(t,
		one(fipePath, `[{"nome":"Fiat","valor":"104"},{"nome":"Acura","valor":"1"}]`)))
	if err != nil || len(brands) != 2 || brands[0].Code != "1" || brands[1].Name != "Fiat" {
		t.Errorf("Fipe = %+v, %v; want by code", brands, err)
	}
	_, err = brasilapi.Fipe(context.Background(), serve(t, one(fipePath, `[{"nome":"Fiat"}]`)))
	wantKind(t, err, apis.KindUpstream)
}

func TestPixParticipants(t *testing.T) {
	t.Parallel()
	parts, err := brasilapi.PixParticipants(context.Background(), serve(t, one(pixPath,
		`[{"ispb":"35534511","nome":"A27 IP S/A","nome_reduzido":"A27","modalidade_participacao":"Direta",`+
			`"tipo_participacao":"Direta","inicio_operacao":null},`+
			`{"ispb":"24313102","nome":"99PAY","nome_reduzido":"99PAY","modalidade_participacao":"Direta",`+
			`"tipo_participacao":"Direta","inicio_operacao":"2021-01-01"}]`)))
	if err != nil || len(parts) != 2 || parts[0].Ispb != "24313102" || parts[0].StartedOn == nil ||
		parts[1].StartedOn != nil {
		t.Errorf("PixParticipants = %+v, %v; want by ISPB", parts, err)
	}
	_, err = brasilapi.PixParticipants(context.Background(), serve(t, one(pixPath, `[{"ispb":"1"}]`)))
	wantKind(t, err, apis.KindUpstream)
}

func TestRates(t *testing.T) {
	t.Parallel()
	rates, err := brasilapi.Rates(context.Background(), serve(t, one(ratesPath,
		`[{"nome":"Selic","valor":13.75},{"nome":"CDI","valor":13.0},{"nome":"IPCA","valor":4}]`)))
	if err != nil || len(rates) != 3 || rates[0].Name != "CDI" || rates[0].Value != "13" ||
		rates[2].Value != "13.75" {
		t.Errorf("Rates = %+v, %v; want by name, values as decimal text", rates, err)
	}
	for _, body := range []string{`[{"nome":"X","valor":1e-7}]`, `[{"nome":"X","valor":"13.75"}]`, `[{"nome":"X"}]`} {
		_, err = brasilapi.Rates(context.Background(), serve(t, one(ratesPath, body)))
		wantKind(t, err, apis.KindUpstream)
	}
}
