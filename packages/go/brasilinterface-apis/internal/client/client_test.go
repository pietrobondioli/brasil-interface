package client_test

import (
	"context"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

const (
	fn     = "test.fn"
	noWait = "none"
)

// server answers every request with h and counts the requests.
func server(t *testing.T, h http.HandlerFunc) (*httptest.Server, *atomic.Int32) {
	t.Helper()
	var hits atomic.Int32
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hits.Add(1)
		h(w, r)
	}))
	t.Cleanup(s.Close)
	return s, &hits
}

func status(code int, headers map[string]string, body string) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		for k, v := range headers {
			w.Header().Set(k, v)
		}
		w.WriteHeader(code)
		_, _ = io.WriteString(w, body)
	}
}

func newClient(t *testing.T, base string, opts ...apis.Option) *client.Client {
	t.Helper()
	c, err := client.New(t.Context(), fn, base, opts)
	if err != nil {
		t.Fatal(err)
	}
	return c
}

func kindOf(err error) apis.Kind {
	var e *apis.Error
	if errors.As(err, &e) {
		return e.Kind
	}
	return ""
}

func TestReplies(t *testing.T) {
	t.Parallel()
	s, _ := server(t, status(200, nil, "hello"))
	c := newClient(t, s.URL+"/")
	reply, err := c.Get(context.Background(), "/x")
	if err != nil || reply.NotFound || string(reply.Body) != "hello" {
		t.Fatalf("Get = %+v, %v", reply, err)
	}
	body, err := c.Body(context.Background(), "/x")
	if err != nil || string(body) != "hello" {
		t.Fatalf("Body = %q, %v", body, err)
	}
}

func TestNotFound(t *testing.T) {
	t.Parallel()
	s, _ := server(t, status(404, nil, `{"erro":"x"}`))
	c := newClient(t, s.URL)
	if reply, err := c.Get(context.Background(), "/x"); err != nil || !reply.NotFound {
		t.Fatalf("404 Get = %+v, %v; want a not-found reply", reply, err)
	}
	_, err := c.Body(context.Background(), "/x")
	if kindOf(err) != apis.KindNotFound || !errors.Is(err, apis.ErrNotFound) {
		t.Fatalf("404 Body = %v; want not_found", err)
	}
	if err.Error() != "HTTP 404" {
		t.Errorf("message = %q", err.Error())
	}
}

func TestUserAgentAndSlash(t *testing.T) {
	t.Parallel()
	var got string
	s, _ := server(t, func(w http.ResponseWriter, r *http.Request) {
		got = r.UserAgent() + " " + r.URL.Path
		w.WriteHeader(200)
	})
	ua := "tester/1"
	c := newClient(t, s.URL+"/", func(cfg *apis.Config) { cfg.UserAgent = &ua })
	if _, err := c.Get(context.Background(), "/x"); err != nil {
		t.Fatal(err)
	}
	if got != "tester/1 /x" {
		t.Errorf("request = %q", got)
	}
	s2, _ := server(t, func(w http.ResponseWriter, r *http.Request) {
		got = r.UserAgent()
		w.WriteHeader(200)
	})
	c = newClient(t, s2.URL, nil) // a nil option is an absent one
	if _, err := c.Get(context.Background(), "/"); err != nil {
		t.Fatal(err)
	}
	if got != "brasil-interface/0.1.0" {
		t.Errorf("default User-Agent = %q", got)
	}
}

func TestTimeoutOption(t *testing.T) {
	t.Parallel()
	for _, d := range []time.Duration{0, -time.Second} {
		_, err := client.New(t.Context(), fn, "http://x", []apis.Option{
			func(cfg *apis.Config) { cfg.Timeout = &d },
		})
		var e *apis.Error
		if !errors.As(err, &e) || e.Kind != apis.KindInvalidArgument || e.Field != "timeout" {
			t.Errorf("timeout %v: %v", d, err)
		}
	}
	long := 100 * 365 * 24 * time.Hour
	c := newClient(t, "http://x", func(cfg *apis.Config) { cfg.Timeout = &long })
	if client.TimeoutOf(c) != 365*24*time.Hour {
		t.Errorf("long timeout = %v; want a year", client.TimeoutOf(c))
	}
	if client.TimeoutOf(newClient(t, "http://x")) != 10*time.Second {
		t.Error("default timeout is not 10 seconds")
	}
}

// newWithBase is a client whose baseUrl option is base.
func newWithBase(base string) (*client.Client, error) {
	return client.New(context.Background(), fn, "http://x", []apis.Option{
		func(cfg *apis.Config) { cfg.BaseURL = &base },
	})
}

func TestBaseURLMustBeAbsoluteHTTP(t *testing.T) {
	t.Parallel()
	bad := []string{
		"", "api.example", "/relative", "ftp://x", "https://", "https:host", "https:///host", "https://:443",
		"//host/x", "http://h?", "http://h#", "http://h/a?b=1", "http://h/a#x",
	}
	for _, base := range bad {
		_, err := newWithBase(base)
		var e *apis.Error
		if !errors.As(err, &e) || e.Kind != apis.KindInvalidArgument || e.Field != "baseUrl" {
			t.Errorf("baseUrl %q: %v; want invalid_argument on baseUrl", base, err)
		}
	}
}

func TestBaseURLAcceptsAbsoluteHTTP(t *testing.T) {
	t.Parallel()
	for _, base := range []string{"HTTPS://h", "http://h:8080/"} {
		if _, err := newWithBase(base); err != nil {
			t.Errorf("baseUrl %q refused: %v", base, err)
		}
	}
}

// TestHugeRetryAfterIsRateLimited: a Retry-After too big for an integer is still rate_limited.
func TestHugeRetryAfterIsRateLimited(t *testing.T) {
	t.Parallel()
	s, hits := server(t, status(429, map[string]string{"Retry-After": "99999999999999999999"}, ""))
	_, err := newClient(t, s.URL).Get(context.Background(), "/")
	if kindOf(err) != apis.KindRateLimited || hits.Load() != 1 {
		t.Errorf("huge Retry-After = %v after %d requests; want rate_limited", err, hits.Load())
	}
}

func TestBaseOption(t *testing.T) {
	t.Parallel()
	base := "http://base.example"
	c := newClient(t, "http://default.example", func(cfg *apis.Config) { cfg.BaseURL = &base })
	if _, err := c.Get(context.Background(), "/x"); err == nil {
		t.Fatal("expected a network error for an unreachable host")
	}
}

func TestStatusesAndRetries(t *testing.T) {
	t.Parallel()
	s500, hits := server(t, status(500, nil, ""))
	_, err := newClient(t, s500.URL).Get(context.Background(), "/")
	if kindOf(err) != apis.KindUpstream || hits.Load() != 1 {
		t.Errorf("500 = %v after %d requests; want upstream, no retry", err, hits.Load())
	}
	s302, hits := server(t, status(302, map[string]string{"Location": "/elsewhere"}, ""))
	_, err = newClient(t, s302.URL).Get(context.Background(), "/")
	if kindOf(err) != apis.KindUpstream || hits.Load() != 1 {
		t.Errorf("302 = %v after %d requests; want upstream, redirect not followed", err, hits.Load())
	}
	s502, hits := server(t, status(502, nil, ""))
	_, err = newClient(t, s502.URL).Get(context.Background(), "/")
	if kindOf(err) != apis.KindUpstream || hits.Load() != 3 {
		t.Errorf("502 = %v after %d requests; want upstream after 3", err, hits.Load())
	}
}

func TestRetryThenSuccess(t *testing.T) {
	t.Parallel()
	var n atomic.Int32
	s, _ := server(t, func(w http.ResponseWriter, _ *http.Request) {
		if n.Add(1) == 1 {
			w.WriteHeader(503)
			return
		}
		_, _ = io.WriteString(w, "ok")
	})
	reply, err := newClient(t, s.URL).Get(context.Background(), "/")
	if err != nil || string(reply.Body) != "ok" {
		t.Fatalf("Get after a 503 = %q, %v", reply.Body, err)
	}
}

func TestRateLimited(t *testing.T) {
	t.Parallel()
	future := time.Now().Add(time.Hour).UTC().Format(http.TimeFormat)
	past := time.Now().Add(-time.Hour).UTC().Format(http.TimeFormat)
	cases := map[string]string{"30": "30s", "soon": noWait, "": noWait, past: "0s", future: "1h0m0s"}
	for header, want := range cases {
		if got := retryAfterGot(t, header); got != want {
			t.Errorf("Retry-After %q gave %s; want %s", header, got, want)
		}
	}
}

// retryAfterGot is the RetryAfter of the 429 that a server sends with header, rounded to 10 seconds.
func retryAfterGot(t *testing.T, header string) string {
	t.Helper()
	s, hits := server(t, status(429, map[string]string{"Retry-After": header}, ""))
	_, err := newClient(t, s.URL).Get(context.Background(), "/")
	var e *apis.Error
	if !errors.As(err, &e) || e.Kind != apis.KindRateLimited || hits.Load() != 1 {
		t.Fatalf("429 with %q = %v after %d requests", header, err, hits.Load())
	}
	if e.RetryAfter == nil {
		return noWait
	}
	return e.RetryAfter.Round(10 * time.Second).String()
}

func TestTimeoutAndNetworkAreRetried(t *testing.T) {
	t.Parallel()
	s, _ := server(t, func(_ http.ResponseWriter, r *http.Request) {
		select {
		case <-r.Context().Done():
		case <-time.After(300 * time.Millisecond):
		}
	})
	short := 50 * time.Millisecond
	var attempts atomic.Int32
	c := client.Counted(newClient(t, s.URL, func(cfg *apis.Config) { cfg.Timeout = &short }), &attempts)
	_, err := c.Get(context.Background(), "/")
	if kindOf(err) != apis.KindTimeout || !errors.Is(err, apis.ErrTimeout) || attempts.Load() != 3 {
		t.Errorf("slow reply = %v after %d attempts; want timeout after 3", err, attempts.Load())
	}
	closed, _ := server(t, status(200, nil, ""))
	closed.Close()
	_, err = newClient(t, closed.URL).Get(context.Background(), "/")
	if kindOf(err) != apis.KindNetwork || strings.Contains(err.Error(), closed.URL) {
		t.Errorf("closed server = %v; want network, without the URL", err)
	}
}

func TestBodyPassesFailuresOn(t *testing.T) {
	t.Parallel()
	s, _ := server(t, status(500, nil, ""))
	if _, err := newClient(t, s.URL).Body(context.Background(), "/"); kindOf(err) != apis.KindUpstream {
		t.Errorf("Body on 500 = %v; want upstream", err)
	}
}

func TestBrokenBodyIsNetwork(t *testing.T) {
	t.Parallel()
	s, _ := server(t, func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Length", "100")
		w.WriteHeader(200)
		_, _ = io.WriteString(w, "abc")
	})
	_, err := newClient(t, s.URL).Get(context.Background(), "/")
	if kindOf(err) != apis.KindNetwork {
		t.Errorf("short body = %v; want network", err)
	}
}

func TestCancelledContext(t *testing.T) {
	t.Parallel()
	s, hits := server(t, status(200, nil, ""))
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err := newClient(t, s.URL).Get(ctx, "/"); kindOf(err) != apis.KindNetwork {
		t.Errorf("cancelled = %v; want network, not retried", err)
	}
	start := time.Now()
	if _, err := newClient(t, s.URL).Get(context.Background(), "/%zz"); kindOf(err) != apis.KindNetwork ||
		time.Since(start) > time.Second/2 {
		t.Errorf("bad path = %v after %v; want network, not retried", err, time.Since(start))
	}
	if hits.Load() != 0 {
		t.Errorf("%d requests after cancel", hits.Load())
	}
}

func TestCancelDuringWait(t *testing.T) {
	t.Parallel()
	s, hits := server(t, status(502, nil, ""))
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Millisecond)
	defer cancel()
	_, err := newClient(t, s.URL).Get(ctx, "/")
	if kindOf(err) != apis.KindUpstream || hits.Load() != 1 {
		t.Errorf("cancel during the wait = %v after %d requests; want upstream after 1", err, hits.Load())
	}
}

func TestDecodeRefusesBadJSON(t *testing.T) {
	t.Parallel()
	var v []int
	if err := newClient(t, "http://x").Decode([]byte("[1"), &v); kindOf(err) != apis.KindUpstream {
		t.Errorf("bad JSON = %v", err)
	}
}

func TestListRefusesBadShapes(t *testing.T) {
	t.Parallel()
	c := newClient(t, "http://x")
	ints := func(r int) (string, bool) { return strconv.Itoa(r), r > 0 }
	for _, body := range []string{"null", "[1,-1]", "{}"} {
		if _, err := client.List(c, []byte(body), ints); kindOf(err) != apis.KindUpstream {
			t.Errorf("List(%s) = %v; want upstream", body, err)
		}
	}
	if got, err := client.List(c, []byte("[1,2]"), ints); err != nil || len(got) != 2 || got[1] != "2" {
		t.Errorf("List = %v, %v", got, err)
	}
	if got, err := client.List(c, []byte("[]"), ints); err != nil || got == nil || len(got) != 0 {
		t.Errorf("empty List = %v, %v; want a non-nil empty list", got, err)
	}
}

func TestOneRefusesBadShapes(t *testing.T) {
	t.Parallel()
	c := newClient(t, "http://x")
	ints := func(r int) (string, bool) { return strconv.Itoa(r), r > 0 }
	for _, body := range []string{"null", "-1", `"x"`} {
		if _, err := client.One(c, []byte(body), ints); kindOf(err) != apis.KindUpstream {
			t.Errorf("One(%s) = %v; want upstream", body, err)
		}
	}
	if got, err := client.One(c, []byte("7"), ints); err != nil || *got != "7" {
		t.Errorf("One = %v, %v", got, err)
	}
}

func TestErrorValues(t *testing.T) {
	t.Parallel()
	err := client.Refuse("f", apis.KindInvalidArgument, "uf", "C-NORM-9", "bad uf")
	if err.Error() != "bad uf" || err.Function != "f" || err.Field != "uf" {
		t.Errorf("Refuse = %+v", err)
	}
	if !err.Is(apis.ErrInvalidArgument) || err.Is(apis.ErrNotFound) || err.Is(errors.New("other")) {
		t.Error("Is does not match on kind alone")
	}
}

func TestRetryAfterForms(t *testing.T) {
	t.Parallel()
	bad := []string{
		"", "-1", "1.5", "soon", "Wed, 21 Oct 2015 07:28:00 UTC", "Sun, 31 Feb 2027 08:49:37 GMT",
		"Sun, 06 Nov 1994 8:49:37 GMT", "Sun, 06 Nov 1994 24:00:00 GMT", "sun, 06 Nov 1994 08:49:37 GMT",
		"Sun Nov 6 08:49:37 1994",
	}
	for _, header := range bad {
		expectNoRetryAfter(t, header)
	}
	past := []string{
		"Wed, 21 Oct 2015 07:28:00 GMT", "Wed, 31 Dec 1969 07:28:00 GMT", "Sunday, 06-Nov-94 08:49:37 GMT",
		"Sun Nov  6 08:49:37 1994", " \t Sun Nov  6 08:49:37 1994\t",
	}
	for _, header := range past {
		expectRetryAfter(t, header, 0)
	}
	expectRetryAfter(t, " \t120\t ", 120*time.Second)
}

// expectRetryAfter checks that RetryAfter(header) is want.
func expectRetryAfter(t *testing.T, header string, want time.Duration) {
	t.Helper()
	if got := client.RetryAfter(header); got == nil || *got != want {
		t.Errorf("RetryAfter(%q) = %v; want %v", header, got, want)
	}
}

// expectNoRetryAfter checks that RetryAfter(header) gives none.
func expectNoRetryAfter(t *testing.T, header string) {
	t.Helper()
	if got := client.RetryAfter(header); got != nil {
		t.Errorf("RetryAfter(%q) = %v; want none", header, *got)
	}
}

// TestRetryAfterDateIsRelativeToNow checks the two-digit year rule: a year up to 50 years ahead is in this
// century, and a later one is the century before.
func TestRetryAfterDateIsRelativeToNow(t *testing.T) {
	t.Parallel()
	now := time.Now().UTC()
	soon := now.AddDate(10, 0, 0).Format("Monday, 02-Jan-06 15:04:05 GMT")
	if got := client.RetryAfter(soon); got == nil || *got < 9*time.Hour*24*365 {
		t.Errorf("RetryAfter(%q) = %v; want about 10 years", soon, got)
	}
	far := now.AddDate(60, 0, 0).Format("Monday, 02-Jan-06 15:04:05 GMT")
	if got := client.RetryAfter(far); got == nil || *got != 0 {
		t.Errorf("RetryAfter(%q) = %v; want 0, the year is 40 years back", far, got)
	}
	later := now.AddDate(20, 0, 0).Format("Mon, 02 Jan 2006 15:04:05 GMT")
	if got := client.RetryAfter(later); got == nil || *got < 19*time.Hour*24*365 {
		t.Errorf("RetryAfter(%q) = %v; want about 20 years", later, got)
	}
}

func TestTrim(t *testing.T) {
	t.Parallel()
	if got := client.Trim(" \t 　\u0085ab\u200b\ufeff\u001c"); got != "ab\u200b\ufeff\u001c" {
		t.Errorf("Trim = %q", got)
	}
}

// TestDroppedConnectionIsNotSentAgain answers once, then drops every connection. net/http sends a GET again by
// itself when a kept connection drops, so a client that keeps them makes more than three requests.
func TestDroppedConnectionIsNotSentAgain(t *testing.T) {
	t.Parallel()
	var n atomic.Int32
	s, hits := server(t, func(w http.ResponseWriter, _ *http.Request) {
		if n.Add(1) > 1 {
			panic(http.ErrAbortHandler)
		}
		_, _ = io.WriteString(w, "ok")
	})
	c := newClient(t, s.URL)
	if _, err := c.Get(context.Background(), "/"); err != nil {
		t.Fatal(err)
	}
	if _, err := c.Get(context.Background(), "/"); kindOf(err) != apis.KindNetwork || hits.Load() != 1+3 {
		t.Errorf("dropped connection = %v after %d requests; want network after 3 more", err, hits.Load()-1)
	}
}

// TestTransportIsItsOwn checks the transport every client uses: the proxy of the environment, no kept connection,
// and not the default one, which a program may replace with any http.RoundTripper.
func TestTransportIsItsOwn(t *testing.T) {
	t.Parallel()
	got := client.TransportOf(newClient(t, "http://x"))
	own, ok := got.(*http.Transport)
	if !ok || got == http.DefaultTransport || !own.DisableKeepAlives || own.Proxy == nil {
		t.Errorf("transport = %#v", got)
	}
	if got != client.TransportOf(newClient(t, "http://y")) {
		t.Error("two clients have two transports")
	}
}
