package cep_test

import (
	"context"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/cep"
)

const (
	viaPath    = "/ws/01001000/json/"
	brasilPath = "/api/cep/v2/01001000"
	viaBody    = `{"cep":"01001-000","logradouro":"Praça da Sé","complemento":"lado ímpar","bairro":"Sé",` +
		`"localidade":"São Paulo","uf":"SP","ibge":"3550308"}`
	brasilBody = `{"cep":"01001000","state":"SP","city":"São Paulo","neighborhood":"Sé","street":"Praça da Sé"}`
	searchPath = "/ws/SP/S%C3%A3o%20Paulo/Paulista/json/"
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

// wantRefusal fails unless err is of kind k, naming field and rule.
func wantRefusal(t *testing.T, err error, k apis.Kind, field, rule string) {
	t.Helper()
	wantKind(t, err, k)
	var e *apis.Error
	_ = errors.As(err, &e)
	if e.Field != field || e.Rule != rule {
		t.Fatalf("field %q rule %q; want %q %q", e.Field, e.Rule, field, rule)
	}
}

func TestGetAddressInfoViaCep(t *testing.T) {
	t.Parallel()
	got, err := cep.GetAddressInfo(context.Background(), " 01001-000 ", serve(t, one(viaPath, viaBody)))
	if err != nil || got == nil {
		t.Fatalf("GetAddressInfo = %+v, %v", got, err)
	}
	if got.Cep != "01001000" || got.Uf != "SP" || got.City != "São Paulo" {
		t.Errorf("GetAddressInfo = %+v", got)
	}
	if got.Neighborhood != "Sé" || got.Street != "Praça da Sé" {
		t.Errorf("GetAddressInfo places = %+v", got)
	}
	_, err = cep.GetAddressInfo(context.Background(), "01001000", serve(t, map[string]reply{viaPath: {status: 404}}))
	wantKind(t, err, apis.KindNotFound)
}

func TestGetAddressInfoViaCepNone(t *testing.T) {
	t.Parallel()
	for _, body := range []string{`{"erro":"true"}`, `{"erro":true}`} {
		none, err := cep.GetAddressInfo(context.Background(), "99999999", serve(t, one("/ws/99999999/json/", body)))
		if err != nil || none != nil {
			t.Errorf("%s: %v, %v; want nil, nil", body, none, err)
		}
	}
}

func TestGetAddressInfoViaCepShapeErrors(t *testing.T) {
	t.Parallel()
	for _, body := range []string{`{"erro":false}`, `{"cep":"0100100"}`, `[]`, `null`, `{`} {
		_, err := cep.GetAddressInfo(context.Background(), "01001000", serve(t, one(viaPath, body)))
		wantKind(t, err, apis.KindUpstream)
	}
}

func TestGetAddressInfoBrasilApi(t *testing.T) {
	t.Parallel()
	opt := cep.WithProvider(cep.ProviderBrasilAPI)
	got, err := cep.GetAddressInfo(context.Background(), "01001-000", opt, serve(t, one(brasilPath, brasilBody)))
	if err != nil || got == nil || got.Cep != "01001000" || got.City != "São Paulo" {
		t.Errorf("brasilApi = %+v, %v", got, err)
	}
	none, err := cep.GetAddressInfo(context.Background(), "99999990", opt,
		serve(t, map[string]reply{"/api/cep/v2/99999990": {status: 404}}))
	if err != nil || none != nil {
		t.Errorf("brasilApi 404 = %v, %v; want nil, nil", none, err)
	}
	for _, body := range []string{
		`{"cep":"0100-1000","state":"SP","city":"","neighborhood":"","street":""}`,
		`{"cep":"01001000","state":"SP","city":"","neighborhood":"","street":null}`,
		`{`,
	} {
		_, err := cep.GetAddressInfo(context.Background(), "01001000", opt, serve(t, one(brasilPath, body)))
		wantKind(t, err, apis.KindUpstream)
	}
	_, err = cep.GetAddressInfo(context.Background(), "01001000", opt,
		serve(t, map[string]reply{brasilPath: {status: 500}}))
	wantKind(t, err, apis.KindUpstream)
}

func TestGetAddressInfoRefusesBadValues(t *testing.T) {
	t.Parallel()
	_, err := cep.GetAddressInfo(context.Background(), "1310100")
	wantRefusal(t, err, apis.KindInvalidInput, "cep", "cep.R1")
	_, err = cep.GetAddressInfo(context.Background(), "01310/100")
	wantRefusal(t, err, apis.KindInvalidInput, "cep", "cep.R2")
}

func TestCallsRefuseABadTimeout(t *testing.T) {
	t.Parallel()
	bad := apis.WithTimeout(0)
	_, err := cep.GetAddressInfo(context.Background(), "01001000", bad)
	wantKind(t, err, apis.KindInvalidArgument)
	_, err = cep.GetInfoByAddress(context.Background(), "SP", "São Paulo", "Paulista", bad)
	wantKind(t, err, apis.KindInvalidArgument)
}

func TestGetInfoByAddress(t *testing.T) {
	t.Parallel()
	body := `[{"cep":"01310928","logradouro":"Avenida Paulista","bairro":"Bela Vista",` +
		`"localidade":"São Paulo","uf":"SP"},` +
		`{"cep":"01311200","logradouro":"Rua","bairro":"","localidade":"São Paulo","uf":"SP"}]`
	got, err := cep.GetInfoByAddress(context.Background(), " sp ", " São Paulo ", "Paulista",
		serve(t, one(searchPath, body)))
	if err != nil || len(got) != 2 || got[0].Street != "Avenida Paulista" || got[0].Cep != "01310928" ||
		got[1].Neighborhood != "" {
		t.Errorf("GetInfoByAddress = %+v, %v", got, err)
	}
	empty, err := cep.GetInfoByAddress(context.Background(), "SP", "São Paulo", "Zzqxw",
		serve(t, one("/ws/SP/S%C3%A3o%20Paulo/Zzqxw/json/", "[]")))
	if err != nil || empty == nil || len(empty) != 0 {
		t.Errorf("empty search = %v, %v; want an empty non-nil list", empty, err)
	}
	_, err = cep.GetInfoByAddress(context.Background(), "XX", "São Paulo", "Paulista")
	wantRefusal(t, err, apis.KindInvalidArgument, "uf", "C-NORM-9")
	_, err = cep.GetInfoByAddress(context.Background(), "SP", "Sa", "Paulista")
	wantRefusal(t, err, apis.KindInvalidInput, "city", "cep.R13")
	_, err = cep.GetInfoByAddress(context.Background(), "SP", "São Paulo", "Pa ")
	wantRefusal(t, err, apis.KindInvalidInput, "street", "cep.R13")
	_, err = cep.GetInfoByAddress(context.Background(), "SP", "São Paulo", "Paulista",
		serve(t, map[string]reply{searchPath: {status: 404}}))
	wantKind(t, err, apis.KindNotFound)
	_, err = cep.GetInfoByAddress(context.Background(), "SP", "São Paulo", "Paulista",
		serve(t, one(searchPath, `{"erro":"true"}`)))
	wantKind(t, err, apis.KindUpstream)
	_, err = cep.GetInfoByAddress(context.Background(), "SP", "São Paulo", "Paulista",
		serve(t, one(searchPath, `[{"cep":"1","logradouro":"","bairro":"","localidade":"","uf":""}]`)))
	wantKind(t, err, apis.KindUpstream)
}

func TestNilOptionsAreSkippedAndTheZeroProviderIsViaCep(t *testing.T) {
	t.Parallel()
	var none apis.Option
	got, err := cep.GetAddressInfo(context.Background(), "01001000", nil, none, cep.WithProvider(cep.Provider{}),
		serve(t, one(viaPath, viaBody)))
	if err != nil || got == nil || got.Cep != "01001000" {
		t.Errorf("zero provider = %+v, %v; want the ViaCEP address", got, err)
	}
}

func TestCityOver256IsInvalidInputBeforeAnyRequest(t *testing.T) {
	t.Parallel()
	_, err := cep.GetInfoByAddress(context.Background(), "SP", strings.Repeat("x", 257), "Paulista", serve(t, nil))
	wantRefusal(t, err, apis.KindInvalidInput, "city", "cep.R13")
}

func TestTextThatIsNotUnicodeIsInvalidInputBeforeAnyRequest(t *testing.T) {
	t.Parallel()
	// A lone surrogate (ED A0 80) and a stray continuation byte are not UTF-8.
	_, err := cep.GetInfoByAddress(context.Background(), "SP", "S\xed\xa0\x80ao", "Paulista", serve(t, nil))
	wantRefusal(t, err, apis.KindInvalidInput, "city", "C-NORM-1")
	_, err = cep.GetInfoByAddress(context.Background(), "SP", "Sao", "Paulista\x80", serve(t, nil))
	wantRefusal(t, err, apis.KindInvalidInput, "street", "C-NORM-1")
}

func TestGetAddressInfoRefusesInvalidUTF8AsC_NORM1(t *testing.T) {
	t.Parallel()
	_, err := cep.GetAddressInfo(context.Background(), "0131\xff100")
	wantRefusal(t, err, apis.KindInvalidInput, "cep", "C-NORM-1")
}
