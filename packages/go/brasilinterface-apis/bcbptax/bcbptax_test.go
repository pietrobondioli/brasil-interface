package bcbptax_test

import (
	"context"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/bcbptax"
)

const (
	usdPath = "/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)" +
		"?@moeda='USD'&@dataCotacao='03-15-2024'&$format=json"
	usd = "USD"
	day = "2024-03-15"
	row = `{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"2024-03-15 13:08:00",` +
		`"cotacaoCompra":4.9931,"cotacaoVenda":4.9937}`
	none      = `{"value":[]}`
	argField  = "currency"
	dateField = "date"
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

// bulletin is a closing bulletin at time, with the buy rate given as JSON.
func bulletin(time, buy string) string {
	return `{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"` + time + `","cotacaoCompra":` + buy +
		`,"cotacaoVenda":1}`
}

// get is one call of GetRate for USD on 2024-03-15, against the routes.
func get(t *testing.T, routes map[string]reply) (*bcbptax.PtaxRate, error) {
	t.Helper()
	got, err := bcbptax.GetRate(context.Background(), usd, day, serve(t, routes))
	return got, errors.Join(err)
}

func kindOf(err error) apis.Kind {
	var e *apis.Error
	if errors.As(err, &e) {
		return e.Kind
	}
	return ""
}

func TestGetRateReadsTheClosingBulletin(t *testing.T) {
	t.Parallel()
	body := `{"value":[` + row + `]}`
	got, err := bcbptax.GetRate(context.Background(), " usd\n", day, serve(t, map[string]reply{usdPath: ok(body)}))
	want := bcbptax.PtaxRate{Date: day, Currency: usd, Buy: "4.9931", Sell: "4.9937"}
	if err != nil || got == nil || *got != want {
		t.Errorf("rate = %v, %v; want %v", got, err, want)
	}
}

func TestGetRateNoneWithoutAClosingBulletin(t *testing.T) {
	t.Parallel()
	intraday := `{"value":[{"tipoBoletim":"Abertura PTAX","dataHoraCotacao":"2024-03-15 10:00:00",` +
		`"cotacaoCompra":4.9,"cotacaoVenda":4.9}]}`
	for _, body := range []string{none, intraday} {
		got, err := get(t, map[string]reply{usdPath: ok(body)})
		if got != nil || err != nil {
			t.Errorf("%s: rate = %v, %v; want none", body, got, err)
		}
	}
}

func TestGetRateShortensDecimals(t *testing.T) {
	t.Parallel()
	body := `{"value":[` + bulletin("x", "13.50") + `]}`
	got, err := get(t, map[string]reply{usdPath: ok(body)})
	if err != nil || got == nil || got.Buy != "13.5" || got.Sell != "1" {
		t.Errorf("rate = %v, %v; want buy 13.5", got, err)
	}
}

// TestGetRateLatestBulletinWins: the bulletin with the latest time wins, whatever its place in the list.
func TestGetRateLatestBulletinWins(t *testing.T) {
	t.Parallel()
	early := bulletin("2024-03-15 12:00:00", "1")
	late := bulletin("2024-03-15 13:00:00", "2")
	for name, body := range map[string]string{
		"late first":  `{"value":[` + late + `,` + early + `]}`,
		"early first": `{"value":[` + early + `,` + late + `]}`,
	} {
		got, err := get(t, map[string]reply{usdPath: ok(body)})
		if err != nil || got == nil || got.Buy != "2" {
			t.Errorf("%s: rate = %v, %v; want the 13:00 bulletin", name, got, err)
		}
	}
}

func TestGetRateRefusesBadArgumentsBeforeAnyRequest(t *testing.T) {
	t.Parallel()
	cases := []struct {
		name     string
		currency string
		date     string
		opts     []apis.Option
		kind     apis.Kind
		field    string
	}{
		{"too short", "US", day, nil, apis.KindInvalidArgument, argField},
		{"space inside", "US D", day, nil, apis.KindInvalidArgument, argField},
		{"accented", "ÚSD", day, nil, apis.KindInvalidArgument, argField},
		{"dotless i", "ıSD", day, nil, apis.KindInvalidArgument, argField},
		{"over 256", strings.Repeat("A", 257), day, nil, apis.KindInvalidArgument, argField},
		{"over 256 before the trim", strings.Repeat(" ", 254) + "USD", day, nil, apis.KindInvalidArgument, argField},
		{"not text", "U\xffSD", day, nil, apis.KindInvalidInput, argField},
		{"no such day", usd, "2024-02-30", nil, apis.KindInvalidInput, dateField},
		{"timeout zero", usd, day, []apis.Option{apis.WithTimeout(0)}, apis.KindInvalidArgument, "timeout"},
	}
	for _, c := range cases {
		opts := append([]apis.Option{serve(t, nil)}, c.opts...)
		got, err := bcbptax.GetRate(context.Background(), c.currency, c.date, opts...)
		var e *apis.Error
		if got != nil || !errors.As(err, &e) || e.Kind != c.kind || e.Field != c.field {
			t.Errorf("%s: %v, %v; want %s on %s", c.name, got, err, c.kind, c.field)
		}
	}
}

func TestGetRateErrorStatuses(t *testing.T) {
	t.Parallel()
	notFound := reply{status: http.StatusNotFound, body: `{"erro":"x"}`}
	if _, err := get(t, map[string]reply{usdPath: notFound}); kindOf(err) != apis.KindNotFound {
		t.Errorf("404: %v; want not_found", err)
	}
	broken := reply{status: http.StatusInternalServerError}
	if _, err := get(t, map[string]reply{usdPath: broken}); kindOf(err) != apis.KindUpstream {
		t.Errorf("500: %v; want upstream", err)
	}
}

func TestGetRateRefusesBadReplies(t *testing.T) {
	t.Parallel()
	bodies := []string{
		"fora do formato", "null", `{}`, `{"value":null}`, `{"value":5}`, `{"value":[5]}`, `{"value":[null]}`,
		`{"value":[{"dataHoraCotacao":"x","cotacaoCompra":1,"cotacaoVenda":1}]}`,
		`{"value":[{"tipoBoletim":"Abertura PTAX","cotacaoCompra":1,"cotacaoVenda":1}]}`,
		`{"value":[{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"x","cotacaoVenda":1}]}`,
		`{"value":[` + bulletin("x", `"1"`) + `]}`,
		`{"value":[{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"x","cotacaoCompra":1,"cotacaoVenda":1e-7}]}`,
		`{"value":[{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"x","cotacaoCompra":1,"cotacaoVenda":null}]}`,
	}
	for _, body := range bodies {
		if got, err := get(t, map[string]reply{usdPath: ok(body)}); got != nil || kindOf(err) != apis.KindUpstream {
			t.Errorf("body %s: %v, %v; want upstream", body, got, err)
		}
	}
}
