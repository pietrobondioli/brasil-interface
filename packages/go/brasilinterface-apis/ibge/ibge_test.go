package ibge_test

import (
	"context"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/ibge"
)

const (
	states    = "/api/v1/localidades/estados"
	regions   = "/api/v1/localidades/regioes"
	munis     = "/api/v1/localidades/estados/SP/municipios"
	muni      = "/api/v1/localidades/municipios/1302603"
	cnae      = "/api/v2/cnae/subclasses/4929902"
	sudeste   = `{"id":3,"sigla":"SE","nome":"Sudeste"}`
	sp        = `{"id":35,"sigla":"SP","nome":"São Paulo","regiao":` + sudeste + `}`
	ro        = `{"id":"11","sigla":"RO","nome":"Rondônia","regiao":{"id":1,"sigla":"N","nome":"Norte"}}`
	norte     = `{"id":1,"sigla":"N","nome":"Norte"}`
	munRecord = `{"id":1302603,"nome":"Manaus","regiao-imediata":{"regiao-intermediaria":{"UF":{"sigla":"AM"}}}}`
	nullBody  = "null"
	emptyList = "[]"
	ufPath    = `{"sigla":"SP"}`
	imm       = `{"regiao-intermediaria":{"UF":` + ufPath + `}}`
)

// reply is one canned answer.
type reply struct {
	status int
	body   string
}

// serve answers each path from routes; any other path is a test failure.
func serve(t *testing.T, routes map[string]reply) apis.Option {
	t.Helper()
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		rep, ok := routes[r.URL.Path]
		if !ok {
			t.Errorf("unexpected request %s", r.URL.Path)
			rep = reply{status: 599}
		}
		w.WriteHeader(rep.status)
		_, _ = io.WriteString(w, rep.body)
	}))
	t.Cleanup(s.Close)
	return apis.WithBaseUrl(s.URL + "/")
}

func ok(body string) reply {
	return reply{status: 200, body: body}
}

func kindOf(err error) apis.Kind {
	var e *apis.Error
	if errors.As(err, &e) {
		return e.Kind
	}
	return ""
}

// expectKind fails the test unless err has the kind want.
func expectKind(t *testing.T, name string, err error, want apis.Kind) {
	t.Helper()
	if kindOf(err) != want {
		t.Errorf("%s: %v; want %s", name, err, want)
	}
}

func TestListStates(t *testing.T) {
	t.Parallel()
	opt := serve(t, map[string]reply{states: ok("[" + sp + "," + ro + "]")})
	got, err := ibge.ListStates(context.Background(), opt)
	if err != nil || len(got) != 2 || got[0].Uf != "RO" || got[0].IbgeCode != "11" || got[1].Region.Code != "SE" {
		t.Fatalf("ListStates = %v, %v", got, err)
	}
}

func TestListStatesRefusesBadReplies(t *testing.T) {
	t.Parallel()
	bodies := []string{
		nullBody, "{}", `[{"id":1}]`,
		`[{"id":true,"sigla":"RO","nome":"x","regiao":` + sudeste + `}]`,
		`[{"id":{"a":1},"sigla":"RO","nome":"x","regiao":` + sudeste + `}]`,
		`[{"id":1.5,"sigla":"RO","nome":"x","regiao":` + sudeste + `}]`,
		`[{"id":1,"sigla":"RO","nome":"x"}]`,
		`[{"id":1,"sigla":"RO","nome":"x","regiao":null}]`,
		`[{"id":1,"sigla":"RO","nome":"x","regiao":{"id":1,"sigla":"N"}}]`,
		`[{"sigla":"RO","nome":"x","regiao":` + sudeste + `}]`,
	}
	for _, body := range bodies {
		_, err := ibge.ListStates(context.Background(), serve(t, map[string]reply{states: ok(body)}))
		expectKind(t, "body "+body, err, apis.KindUpstream)
	}
}

func TestListRegions(t *testing.T) {
	t.Parallel()
	opt := serve(t, map[string]reply{regions: ok("[" + sudeste + "," + norte + "]")})
	got, err := ibge.ListRegions(context.Background(), opt)
	if err != nil || len(got) != 2 || got[0].Code != "N" || got[1].IbgeCode != "3" {
		t.Fatalf("ListRegions = %v, %v", got, err)
	}
	_, err = ibge.ListRegions(context.Background(), serve(t, map[string]reply{regions: ok(`[{"id":1,"sigla":"N"}]`)}))
	expectKind(t, "short region", err, apis.KindUpstream)
}

func TestListMunicipalities(t *testing.T) {
	t.Parallel()
	list := `[{"id":3550308,"nome":"São Paulo","regiao-imediata":` + imm + `},` +
		`{"id":3500105,"nome":"Adamantina","regiao-imediata":` + imm + `}]`
	got, err := ibge.ListMunicipalities(context.Background(), " sp ", serve(t, map[string]reply{munis: ok(list)}))
	if err != nil || len(got) != 2 || got[0].IbgeCode != "3500105" || got[0].Uf != "SP" {
		t.Fatalf("ListMunicipalities = %v, %v", got, err)
	}
	for _, uf := range []string{"XX", "ſP", ""} {
		_, err := ibge.ListMunicipalities(context.Background(), uf)
		expectKind(t, "uf "+uf, err, apis.KindInvalidArgument)
	}
}

func TestListMunicipalitiesRefusesBadReplies(t *testing.T) {
	t.Parallel()
	bodies := []string{
		nullBody,
		`[{"id":1,"nome":"x"}]`,
		`[{"id":1,"nome":"x","regiao-imediata":{}}]`,
		`[{"id":1,"nome":"x","regiao-imediata":{"regiao-intermediaria":{}}}]`,
		`[{"id":1,"nome":"x","regiao-imediata":{"regiao-intermediaria":{"UF":{}}}}]`,
		`[{"nome":"x","regiao-imediata":` + imm + `}]`,
	}
	for _, body := range bodies {
		_, err := ibge.ListMunicipalities(context.Background(), "SP", serve(t, map[string]reply{munis: ok(body)}))
		expectKind(t, "body "+body, err, apis.KindUpstream)
	}
}

func TestGetMunicipality(t *testing.T) {
	t.Parallel()
	got, err := ibge.GetMunicipality(context.Background(), " 1302603 ", serve(t, map[string]reply{muni: ok(munRecord)}))
	if err != nil || got == nil || got.Name != "Manaus" || got.Uf != "AM" || got.IbgeCode != "1302603" {
		t.Fatalf("GetMunicipality = %v, %v", got, err)
	}
	got, err = ibge.GetMunicipality(context.Background(), "1302603", serve(t, map[string]reply{muni: ok(emptyList)}))
	if err != nil || got != nil {
		t.Errorf("unknown code = %v, %v; want a nil pointer", got, err)
	}
}

func TestGetMunicipalityRefusals(t *testing.T) {
	t.Parallel()
	for _, body := range []string{nullBody, "{}", `{"id":1,"nome":"x"}`} {
		_, err := ibge.GetMunicipality(context.Background(), "1302603", serve(t, map[string]reply{muni: ok(body)}))
		expectKind(t, "body "+body, err, apis.KindUpstream)
	}
	_, err := ibge.GetMunicipality(context.Background(), "1302603", serve(t, map[string]reply{muni: {status: 404}}))
	expectKind(t, "404", err, apis.KindNotFound)
	for _, code := range []string{"130260", "13026035", "13026a3", "1302603x", " "} {
		_, err := ibge.GetMunicipality(context.Background(), code)
		expectKind(t, "code "+code, err, apis.KindInvalidArgument)
	}
}

func TestGetCnae(t *testing.T) {
	t.Parallel()
	record := `{"id":"4929902","descricao":"TRANSPORTE","classe":{"id":49299},"observacoes":["a","b"]}`
	got, err := ibge.GetCnae(context.Background(), "4929902", serve(t, map[string]reply{cnae: ok(record)}))
	if err != nil || got == nil || got.ClassCode != "49299" || len(got.Observations) != 2 ||
		got.Description != "TRANSPORTE" {
		t.Fatalf("GetCnae = %v, %v", got, err)
	}
	got, err = ibge.GetCnae(context.Background(), "4929902", serve(t, map[string]reply{cnae: ok(emptyList)}))
	if err != nil || got != nil {
		t.Errorf("unknown code = %v, %v; want a nil pointer", got, err)
	}
}

func TestGetCnaeRefusals(t *testing.T) {
	t.Parallel()
	bodies := []string{
		nullBody,
		`{"id":"1","descricao":"d","classe":{"id":"1"}}`,
		`{"id":"1","descricao":"d"}`,
		`{"id":"1","descricao":"d","classe":{},"observacoes":[]}`,
		`{"id":"1","descricao":"d","classe":{"id":"1"},"observacoes":null}`,
	}
	for _, body := range bodies {
		_, err := ibge.GetCnae(context.Background(), "4929902", serve(t, map[string]reply{cnae: ok(body)}))
		expectKind(t, "body "+body, err, apis.KindUpstream)
	}
	_, err := ibge.GetCnae(context.Background(), "492990")
	expectKind(t, "short code", err, apis.KindInvalidArgument)
}

// TestEveryCallChecksOptionsThenReply: a timeout of 0 is refused before any request, and a 404 is not_found.
func TestEveryCallChecksOptionsThenReply(t *testing.T) {
	t.Parallel()
	calls := map[string]func(context.Context, ...apis.Option) error{
		states:  listStates,
		regions: listRegions,
		munis:   listMunicipalities,
		muni:    getMunicipality,
		cnae:    getCnae,
	}
	for path, call := range calls {
		err := call(context.Background(), apis.WithTimeout(0))
		var e *apis.Error
		if !errors.As(err, &e) || e.Kind != apis.KindInvalidArgument || e.Field != "timeout" {
			t.Errorf("%s with timeout 0: %v", path, err)
		}
		opt := serve(t, map[string]reply{path: {status: 404}})
		expectKind(t, path+" on 404", call(context.Background(), opt), apis.KindNotFound)
	}
}

func listStates(ctx context.Context, o ...apis.Option) error {
	_, err := ibge.ListStates(ctx, o...)
	return wrap(err)
}

func listRegions(ctx context.Context, o ...apis.Option) error {
	_, err := ibge.ListRegions(ctx, o...)
	return wrap(err)
}

func listMunicipalities(ctx context.Context, o ...apis.Option) error {
	_, err := ibge.ListMunicipalities(ctx, "SP", o...)
	return wrap(err)
}

func getMunicipality(ctx context.Context, o ...apis.Option) error {
	_, err := ibge.GetMunicipality(ctx, "1302603", o...)
	return wrap(err)
}

func getCnae(ctx context.Context, o ...apis.Option) error {
	_, err := ibge.GetCnae(ctx, "4929902", o...)
	return wrap(err)
}

// wrap keeps the error's kind for errors.As and adds the call's name.
func wrap(err error) error {
	return errors.Join(err)
}

// TestNilContextIsRefused gives each function a nil context. It is invalid_argument on ctx, before any request.
func TestNilContextIsRefused(t *testing.T) {
	t.Parallel()
	opt := serve(t, nil)
	var none context.Context
	_, states := ibge.ListStates(none, opt)
	_, regions := ibge.ListRegions(none, opt)
	_, municipalities := ibge.ListMunicipalities(none, "SP", opt)
	_, municipality := ibge.GetMunicipality(none, "1302603", opt)
	_, subclass := ibge.GetCnae(none, "4929902", opt)
	for fn, err := range map[string]error{
		"ibge.listStates": states, "ibge.listRegions": regions, "ibge.listMunicipalities": municipalities,
		"ibge.getMunicipality": municipality, "ibge.getCnae": subclass,
	} {
		var e *apis.Error
		if !errors.As(err, &e) || e.Kind != apis.KindInvalidArgument || e.Field != "ctx" || e.Function != fn {
			t.Errorf("%s with a nil context = %v; want invalid_argument on ctx", fn, err)
		}
	}
}

// A code that is not UTF-8 is invalid_input, and no request is sent (DEC-342).
// TestCodeOver256IsInvalidArgumentBeforeTheTrim: 257 code points are refused, though the trim would
// leave a code (C-NORM-8).
func TestCodeOver256IsInvalidArgumentBeforeTheTrim(t *testing.T) {
	t.Parallel()
	s := httptest.NewServer(http.HandlerFunc(func(_ http.ResponseWriter, _ *http.Request) {
		t.Error("a request was sent for a code over 256 code points")
	}))
	t.Cleanup(s.Close)
	code := strings.Repeat(" ", 250) + "3550308"
	_, err := ibge.GetMunicipality(context.Background(), code, apis.WithBaseUrl(s.URL))
	var e *apis.Error
	if !errors.As(err, &e) || e.Kind != apis.KindInvalidArgument || e.Rule != "C-NORM-8" {
		t.Errorf("GetMunicipality(257 code points) = %v; want invalid_argument on C-NORM-8", err)
	}
}

func TestCodeThatIsNotUTF8IsInvalidInputBeforeAnyRequest(t *testing.T) {
	t.Parallel()
	s := httptest.NewServer(http.HandlerFunc(func(_ http.ResponseWriter, _ *http.Request) {
		t.Error("a request was sent for an invalid code")
	}))
	t.Cleanup(s.Close)
	_, err := ibge.GetMunicipality(context.Background(), "\xff550308", apis.WithBaseUrl(s.URL))
	var e *apis.Error
	if !errors.As(err, &e) || e.Kind != apis.KindInvalidInput {
		t.Errorf("GetMunicipality(invalid UTF-8) = %v; want invalid_input", err)
	}
}
