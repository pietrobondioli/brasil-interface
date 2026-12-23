package bcbsgs_test

import (
	"context"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/bcbsgs"
)

const (
	base  = "/dados/serie/bcdata.sgs.433/dados?formato=json"
	q     = base + "&dataInicial=01/01/2024&dataFinal=31/03/2024"
	win1  = base + "&dataInicial=01/01/2010&dataFinal=31/12/2019"
	win2  = base + "&dataInicial=01/01/2020&dataFinal=30/06/2025"
	from  = "2024-01-01"
	to    = "2024-03-31"
	empty = "[]"
	one   = `[{"data":"01/06/2025","valor":"1"}]`
	date1 = "2025-06-01"
)

// reply is one canned answer.
type reply struct {
	status int
	header map[string]string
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
		for k, v := range rep.header {
			w.Header().Set(k, v)
		}
		w.WriteHeader(rep.status)
		_, _ = io.WriteString(w, rep.body)
	}))
	t.Cleanup(s.Close)
	return apis.WithBaseUrl(s.URL)
}

func ok(body string) reply {
	return reply{status: 200, body: body}
}

// get is one call of GetSeries for the 2024 quarter, against the routes.
func get(t *testing.T, routes map[string]reply) ([]bcbsgs.SeriesPoint, error) {
	t.Helper()
	got, err := bcbsgs.GetSeries(context.Background(), 433, from, to, serve(t, routes))
	return got, errors.Join(err)
}

func kindOf(err error) apis.Kind {
	var e *apis.Error
	if errors.As(err, &e) {
		return e.Kind
	}
	return ""
}

func TestGetSeriesReturnsPointsInDateOrder(t *testing.T) {
	t.Parallel()
	got, err := get(t, map[string]reply{q: ok(
		`[{"data":"02/01/2024","valor":"-0.83"},{"data":"01/01/2024","valor":"0.42"}]`)})
	if err != nil || len(got) != 2 || got[0] != (bcbsgs.SeriesPoint{Date: from, Value: "0.42"}) ||
		got[1] != (bcbsgs.SeriesPoint{Date: "2024-01-02", Value: "-0.83"}) {
		t.Errorf("points = %v, %v", got, err)
	}
}

func TestGetSeriesSplitsTenYearWindows(t *testing.T) {
	t.Parallel()
	opt := serve(t, map[string]reply{win1: ok(empty), win2: ok(one)})
	got, err := bcbsgs.GetSeries(context.Background(), 433, "2010-01-01", "2025-06-30", opt)
	if err != nil || len(got) != 1 || got[0].Date != date1 {
		t.Fatalf("points = %v, %v", got, err)
	}
}

func TestGetSeries29FebruaryWindow(t *testing.T) {
	t.Parallel()
	opt := serve(t, map[string]reply{
		base + "&dataInicial=29/02/2012&dataFinal=28/02/2022": ok(empty),
		base + "&dataInicial=01/03/2022&dataFinal=01/03/2022": ok(`[{"data":"01/03/2022","valor":"2"}]`),
	})
	got, err := bcbsgs.GetSeries(context.Background(), 433, "2012-02-29", "2022-03-01", opt)
	if err != nil || len(got) != 1 {
		t.Fatalf("points = %v, %v", got, err)
	}
}

// TestGetSeriesEmptyForErroObject: an erro object in a 404 gives an empty list.
func TestGetSeriesEmptyForErroObject(t *testing.T) {
	t.Parallel()
	for name, rep := range map[string]reply{
		"erro object": {status: 404, body: `{"erro":{"message":"x"}}`},
		"empty list":  ok(empty),
	} {
		got, err := get(t, map[string]reply{q: rep})
		if err != nil || got == nil || len(got) != 0 {
			t.Errorf("%s: points = %v, %v; want an empty non-nil list", name, got, err)
		}
	}
}

// TestGetSeriesNotFoundForOther404: every other 404 is not_found.
func TestGetSeriesNotFoundForOther404(t *testing.T) {
	t.Parallel()
	for _, body := range []string{`{"detail":"x"}`, `{"erro":"x"}`, `[1]`, `{"erro":[1]}`, ""} {
		got, err := get(t, map[string]reply{q: {status: 404, body: body}})
		if got != nil || kindOf(err) != apis.KindNotFound {
			t.Errorf("404 %q: %v, %v; want not_found", body, got, err)
		}
	}
}

func TestGetSeriesRefusesBadReplies(t *testing.T) {
	t.Parallel()
	bodies := []string{
		"null", `{"a":1}`, `["x"]`, `[{"data":"01/01/2024"}]`, `[{"valor":"1"}]`,
		`[{"data":"01/01/2024","valor":"n/d"}]`, `[{"data":"31/02/2024","valor":"1"}]`,
		`[{"data":"2024-01-01","valor":"1"}]`, `[null]`, `[{"data":"01/01/2024","valor":0.42}]`,
		`[{"data":"01/01/2024","valor":"1."}]`,
	}
	for _, body := range bodies {
		if _, err := get(t, map[string]reply{q: ok(body)}); kindOf(err) != apis.KindUpstream {
			t.Errorf("body %s: %v; want upstream", body, err)
		}
	}
}

func TestGetSeriesRefusesBadArguments(t *testing.T) {
	t.Parallel()
	cases := []struct {
		name       string
		code       int64
		start, end string
		kind       apis.Kind
		field      string
	}{
		{"code zero", 0, from, to, apis.KindInvalidArgument, "code"},
		{"code too big", 1 << 53, from, to, apis.KindInvalidArgument, "code"},
		{"bad start", 433, "2024-02-30", to, apis.KindInvalidInput, "startDate"},
		{"bad end", 433, from, "31/03/2024", apis.KindInvalidInput, "endDate"},
		{"start after end", 433, "2024-04-01", to, apis.KindInvalidArgument, "startDate"},
		{"timeout zero", 433, from, to, apis.KindInvalidArgument, "timeout"},
	}
	for _, c := range cases {
		var opts []apis.Option
		if c.field == "timeout" {
			opts = append(opts, apis.WithTimeout(0))
		}
		_, err := bcbsgs.GetSeries(context.Background(), c.code, c.start, c.end, opts...)
		var e *apis.Error
		if !errors.As(err, &e) || e.Kind != c.kind || e.Field != c.field {
			t.Errorf("%s: %v; want %s on %s", c.name, err, c.kind, c.field)
		}
	}
}

func TestGetSeriesPassesFailuresOn(t *testing.T) {
	t.Parallel()
	if _, err := get(t, map[string]reply{q: {status: 500}}); kindOf(err) != apis.KindUpstream {
		t.Errorf("server error: %v; want upstream", err)
	}
	limited := reply{status: 429, header: map[string]string{"Retry-After": "30"}}
	if _, err := get(t, map[string]reply{q: limited}); kindOf(err) != apis.KindRateLimited {
		t.Errorf("limit: %v; want rate_limited", err)
	}
	// The second window fails, so the call fails with that window's error.
	opt := serve(t, map[string]reply{win1: ok(empty), win2: {status: 500}})
	_, err := bcbsgs.GetSeries(context.Background(), 433, "2010-01-01", "2025-06-30", opt)
	if kindOf(err) != apis.KindUpstream {
		t.Errorf("second window: %v; want upstream", err)
	}
}

func TestGetSeriesTimeout(t *testing.T) {
	t.Parallel()
	s := httptest.NewServer(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) {
		select {
		case <-r.Context().Done():
		case <-time.After(200 * time.Millisecond):
		}
	}))
	t.Cleanup(s.Close)
	_, err := bcbsgs.GetSeries(context.Background(), 433, from, to,
		apis.WithBaseUrl(s.URL), apis.WithTimeout(20*time.Millisecond), apis.WithUserAgent("tester"))
	if !errors.Is(err, apis.ErrTimeout) {
		t.Errorf("slow server: %v; want timeout", err)
	}
}

// TestNilContextIsRefused gives GetSeries a nil context. It is invalid_argument on ctx, before any request.
func TestNilContextIsRefused(t *testing.T) {
	t.Parallel()
	opt := serve(t, nil)
	var none context.Context
	_, err := bcbsgs.GetSeries(none, 433, from, to, opt)
	var e *apis.Error
	if !errors.As(err, &e) || e.Kind != apis.KindInvalidArgument || e.Field != "ctx" ||
		e.Function != "bcbSgs.getSeries" {
		t.Errorf("nil context = %v; want invalid_argument on ctx", err)
	}
}

// TestSelicIsSeriesEleven reads series 11 for the 2024 quarter, and its errors name bcbSgs.selic.
func TestSelicIsSeriesEleven(t *testing.T) {
	t.Parallel()
	opt := serve(t, map[string]reply{
		"/dados/serie/bcdata.sgs.11/dados?formato=json&dataInicial=01/01/2024&dataFinal=31/03/2024": ok(one),
	})
	got, err := bcbsgs.Selic(context.Background(), from, to, opt)
	if err != nil || len(got) != 1 || got[0] != (bcbsgs.SeriesPoint{Date: date1, Value: "1"}) {
		t.Errorf("points = %v, %v", got, err)
	}
	_, err = bcbsgs.Selic(context.Background(), "2024-02-30", to)
	var e *apis.Error
	if !errors.As(err, &e) || e.Kind != apis.KindInvalidInput || e.Function != "bcbSgs.selic" {
		t.Errorf("bad start = %v; want invalid_input from bcbSgs.selic", err)
	}
}

// TestIpcaIsSeries433 reads series 433 for the 2024 quarter, and its errors name bcbSgs.ipca.
func TestIpcaIsSeries433(t *testing.T) {
	t.Parallel()
	got, err := get(t, map[string]reply{q: ok(one)})
	if err != nil || len(got) != 1 || got[0] != (bcbsgs.SeriesPoint{Date: date1, Value: "1"}) {
		t.Errorf("points = %v, %v", got, err)
	}
	_, err = bcbsgs.Ipca(context.Background(), "2024-02-30", to)
	var e *apis.Error
	if !errors.As(err, &e) || e.Kind != apis.KindInvalidInput || e.Function != "bcbSgs.ipca" {
		t.Errorf("bad start = %v; want invalid_input from bcbSgs.ipca", err)
	}
}

// TestCdiIsSeries12 reads series 12 for the 2024 quarter, and its errors name bcbSgs.cdi.
func TestCdiIsSeries12(t *testing.T) {
	t.Parallel()
	opt := serve(t, map[string]reply{
		"/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial=01/01/2024&dataFinal=31/03/2024": ok(one),
	})
	got, err := bcbsgs.Cdi(context.Background(), from, to, opt)
	if err != nil || len(got) != 1 || got[0] != (bcbsgs.SeriesPoint{Date: date1, Value: "1"}) {
		t.Errorf("points = %v, %v", got, err)
	}
	_, err = bcbsgs.Cdi(context.Background(), "2024-02-30", to)
	var e *apis.Error
	if !errors.As(err, &e) || e.Kind != apis.KindInvalidInput || e.Function != "bcbSgs.cdi" {
		t.Errorf("bad start = %v; want invalid_input from bcbSgs.cdi", err)
	}
}
