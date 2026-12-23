package bcbfocus_test

import (
	"context"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"reflect"
	"strings"
	"testing"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/bcbfocus"
)

const (
	ipca = "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?" +
		"$filter=Indicador%20eq%20%27IPCA%27&$orderby=Data%20desc,DataReferencia%20desc&$format=json"
	indicatorField = "indicator"
	ipcaName       = "IPCA"
	// full is one valid row. The bad rows of the tests change one field of it.
	full = `{"Indicador":"IPCA","IndicadorDetalhe":null,"Data":"2026-12-18","DataReferencia":"2030","Media":3.8708,` +
		`"Mediana":3.95,"DesvioPadrao":0.5804,"Minimo":3,"Maximo":6.78,"numeroRespondentes":118,"baseCalculo":0}`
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

func ok(body string) reply {
	return reply{status: http.StatusOK, body: body}
}

func strPtr(s string) *string {
	return &s
}

func intPtr(n int64) *int64 {
	return &n
}

// get is one call of GetExpectations for IPCA, against the routes.
func get(t *testing.T, routes map[string]reply) ([]bcbfocus.Expectation, error) {
	t.Helper()
	got, err := bcbfocus.GetExpectations(context.Background(), ipcaName, serve(t, routes))
	return got, errors.Join(err)
}

func kindOf(err error) apis.Kind {
	var e *apis.Error
	if errors.As(err, &e) {
		return e.Kind
	}
	return ""
}

func TestGetExpectationsReadsEveryRowInOrder(t *testing.T) {
	t.Parallel()
	next := strings.Replace(full, `"DataReferencia":"2030"`, `"DataReferencia":"2029"`, 1)
	got, err := get(t, map[string]reply{ipca: ok(`{"value":[` + full + `,` + next + `]}`)})
	want := bcbfocus.Expectation{
		Indicator: "IPCA", SurveyDate: "2026-12-18", ReferenceYear: "2030", Mean: "3.8708", Median: "3.95",
		StandardDeviation: "0.5804", Min: strPtr("3"), Max: strPtr("6.78"), Respondents: intPtr(118),
	}
	if err != nil || len(got) != 2 || !reflect.DeepEqual(got[0], want) || got[1].ReferenceYear != "2029" {
		t.Errorf("rows = %+v, %v; want the 2030 row, then the 2029 row", got, err)
	}
}

func TestGetExpectationsNullsAndShortDecimals(t *testing.T) {
	t.Parallel()
	row := `{"Indicador":"IPCA","IndicadorDetalhe":"Taxa","Data":"2026-12-18","DataReferencia":"2030","Media":13.50,` +
		`"Mediana":13.0,"DesvioPadrao":0.5804,"Minimo":null,"Maximo":6.0,"numeroRespondentes":null,"baseCalculo":0}`
	got, err := get(t, map[string]reply{ipca: ok(`{"value":[` + row + `]}`)})
	want := bcbfocus.Expectation{
		Indicator: "IPCA", Detail: strPtr("Taxa"), SurveyDate: "2026-12-18", ReferenceYear: "2030",
		Mean: "13.5", Median: "13", StandardDeviation: "0.5804", Max: strPtr("6"),
	}
	if err != nil || len(got) != 1 || !reflect.DeepEqual(got[0], want) {
		t.Errorf("rows = %+v, %v; want %+v", got, err, want)
	}
}

func TestGetExpectationsEmptyListIsNotNil(t *testing.T) {
	t.Parallel()
	got, err := get(t, map[string]reply{ipca: ok(`{"value":[]}`)})
	if err != nil || got == nil || len(got) != 0 {
		t.Errorf("rows = %v, %v; want an empty non-nil list", got, err)
	}
}

// TestGetExpectationsFilterQuotesTheIndicator: the spaces are trimmed, and each quote is doubled in the filter.
func TestGetExpectationsFilterQuotesTheIndicator(t *testing.T) {
	t.Parallel()
	route := "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?" +
		"$filter=Indicador%20eq%20%27IPCA%20%27%27X%27&$orderby=Data%20desc,DataReferencia%20desc&$format=json"
	got, err := bcbfocus.GetExpectations(context.Background(), "  IPCA 'X ",
		serve(t, map[string]reply{route: ok(`{"value":[]}`)}))
	if err != nil || got == nil {
		t.Errorf("rows = %v, %v; want the quoted filter", got, err)
	}
}

func TestGetExpectationsRefusesBadIndicatorsBeforeAnyRequest(t *testing.T) {
	t.Parallel()
	cases := []struct {
		name      string
		indicator string
		opts      []apis.Option
		kind      apis.Kind
		field     string
	}{
		{"over 256", strings.Repeat("x", 257), nil, apis.KindInvalidArgument, indicatorField},
		{"not text", "I\xffPCA", nil, apis.KindInvalidInput, indicatorField},
		{"only spaces", "  \u3000 ", nil, apis.KindInvalidArgument, indicatorField},
		{"timeout zero", ipcaName, []apis.Option{apis.WithTimeout(0)}, apis.KindInvalidArgument, "timeout"},
	}
	for _, c := range cases {
		opts := append([]apis.Option{serve(t, nil)}, c.opts...)
		got, err := bcbfocus.GetExpectations(context.Background(), c.indicator, opts...)
		var e *apis.Error
		if got != nil || !errors.As(err, &e) || e.Kind != c.kind || e.Field != c.field {
			t.Errorf("%s: %v, %v; want %s on %s", c.name, got, err, c.kind, c.field)
		}
	}
}

func TestGetExpectationsErrorStatuses(t *testing.T) {
	t.Parallel()
	notFound := reply{status: http.StatusNotFound, body: `{"erro":"nao existe"}`}
	if _, err := get(t, map[string]reply{ipca: notFound}); kindOf(err) != apis.KindNotFound {
		t.Errorf("404: %v; want not_found", err)
	}
	badFilter := reply{status: http.StatusBadRequest, body: `{"codigo":400}`}
	if _, err := get(t, map[string]reply{ipca: badFilter}); kindOf(err) != apis.KindUpstream {
		t.Errorf("400: %v; want upstream", err)
	}
}

// TestGetExpectationsRefusesBadReplies: a reply that is not a list of whole rows is upstream. Each bad row is
// full with one field changed or removed.
func TestGetExpectationsRefusesBadReplies(t *testing.T) {
	t.Parallel()
	refused := func(body string) {
		t.Helper()
		if got, err := get(t, map[string]reply{ipca: ok(body)}); got != nil || kindOf(err) != apis.KindUpstream {
			t.Errorf("body %s: %v, %v; want upstream", body, got, err)
		}
	}
	for _, body := range []string{
		"fora do formato", "null", `{}`, `{"value":null}`, `{"value":5}`, `{"value":[5]}`, `{"value":[null]}`,
	} {
		refused(body)
	}
	changes := [][2]string{
		{`"Media":3.8708,`, ``},
		{`"Minimo":3,`, ``},
		{`"Indicador":"IPCA"`, `"Indicador":null`},
		{`"IndicadorDetalhe":null`, `"IndicadorDetalhe":5`},
		{`"Data":"2026-12-18"`, `"Data":"2026-02-30"`},
		{`"Data":"2026-12-18"`, `"Data":"2026-1-05"`},
		{`"DataReferencia":"2030"`, `"DataReferencia":2030`},
		{`"Media":3.8708`, `"Media":"3.8708"`},
		{`"Media":3.8708`, `"Media":1e2`},
		{`"Minimo":3`, `"Minimo":"3"`},
		{`"numeroRespondentes":118`, `"numeroRespondentes":1.5`},
		{`"numeroRespondentes":118`, `"numeroRespondentes":"118"`},
		{`"baseCalculo":0`, `"baseCalculo":null`},
		{`"baseCalculo":0`, `"baseCalculo":"10"`},
	}
	for _, c := range changes {
		if !strings.Contains(full, c[0]) {
			t.Fatalf("the row has no %s", c[0])
		}
		refused(`{"value":[` + strings.Replace(full, c[0], c[1], 1) + `]}`)
	}
}
