package client_test

import (
	"context"
	"errors"
	"fmt"
	"io"
	"net/http"
	"strings"
	"testing"
	"time"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
)

// TestBaseURLRefusedBeforeAnyRequest: user info, a backslash, a dot segment, a % in the host and a bad port are
// invalid_argument on baseUrl, and the message never shows the user info (DEC-348, DEC-350).
func TestBaseURLRefusedBeforeAnyRequest(t *testing.T) {
	t.Parallel()
	s, _ := server(t, status(200, nil, "[]"))
	host := strings.TrimPrefix(s.URL, "http://")
	port := host[strings.LastIndexByte(host, ':')+1:]
	bad := []string{
		"http://user:secret@" + host, "http://@" + host, "http://" + host + `\@127.0.0.2:1`,
		"http://" + host + `/a\b`, "http://" + host + "/a/../b", "http://" + host + "/./b",
		"http://" + host + "/%2e%2E/b", "http://127.0.0.1:", "http://127.0.0.1:0" + port,
		"http://127.0.0.1:65536", "http://127.0.0.1:123456", "http://a%41.example:" + port,
		"http://[fe80::1%25eth0]:" + port, "http://[abc]:80", "http://[::1]x:80",
		"http://[1.2.3.4]:80", "http://[::1:80", "http://h]:80",
	}
	for _, base := range bad {
		_, err := newWithBase(base)
		var e *apis.Error
		if !errors.As(err, &e) || e.Kind != apis.KindInvalidArgument || e.Field != "baseUrl" {
			t.Errorf("baseUrl %q: %v; want invalid_argument on baseUrl", base, err)
		}
		if err != nil && strings.Contains(err.Error(), "secret") {
			t.Errorf("baseUrl %q: the error shows the user info: %v", base, err)
		}
	}
}

func TestBaseURLWithOneHostAndAPortIsAccepted(t *testing.T) {
	t.Parallel()
	good := []string{"http://my_host.example:8080", "http://[::1]:8080", "http://[::1]", "http://h:65535/a/b.c/"}
	for _, base := range good {
		if _, err := newWithBase(base); err != nil {
			t.Errorf("baseUrl %q refused: %v", base, err)
		}
	}
}

// TestChunkedBodyWithoutItsLastChunkIsNetwork: the body ends before its zero-length chunk, so it is network after
// the retries (DEC-340).
func TestChunkedBodyWithoutItsLastChunkIsNetwork(t *testing.T) {
	t.Parallel()
	s, hits := server(t, raw("HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n5\r\n[\"a\"]\r\n"))
	_, err := newClient(t, s.URL).Get(context.Background(), "/")
	if kindOf(err) != apis.KindNetwork || hits.Load() != 3 {
		t.Errorf("chunked body cut short = %v after %d requests; want network after 3", err, hits.Load())
	}
}

// TestErrorBodyThatStallsIsDecidedByItsStatus: a 500 or a 429 is decided once its headers are in, without reading
// the body that stalls (DEC-340).
func TestErrorBodyThatStallsIsDecidedByItsStatus(t *testing.T) {
	t.Parallel()
	cases := []struct {
		status int
		kind   apis.Kind
	}{
		{http.StatusInternalServerError, apis.KindUpstream},
		{http.StatusTooManyRequests, apis.KindRateLimited},
	}
	for _, tc := range cases {
		head := fmt.Sprintf("HTTP/1.1 %d %s\r\nContent-Length: 100\r\n\r\nx", tc.status, http.StatusText(tc.status))
		s, _ := server(t, stalled(head, 1500*time.Millisecond))
		started := time.Now()
		c := newClient(t, s.URL, apis.WithTimeout(time.Second))
		_, err := c.Get(context.Background(), "/")
		if kindOf(err) != tc.kind || time.Since(started) > 900*time.Millisecond {
			t.Errorf("status %d with a stalled body = %v after %v; want %v at once",
				tc.status, err, time.Since(started), tc.kind)
		}
	}
}

// raw answers with the bytes of head and closes the connection, so nothing is added to them.
func raw(head string) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		conn, _, err := http.NewResponseController(w).Hijack()
		if err != nil {
			return
		}
		defer func() { _ = conn.Close() }()
		_, _ = io.WriteString(conn, head)
	}
}

// stalled sends the bytes of head, then keeps the connection open for d.
func stalled(head string, d time.Duration) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		conn, _, err := http.NewResponseController(w).Hijack()
		if err != nil {
			return
		}
		defer func() { _ = conn.Close() }()
		_, _ = io.WriteString(conn, head)
		time.Sleep(d)
	}
}

// TestTwoRetryAfterHeadersGiveNoWait: a reply with two Retry-After headers has no wait (DEC-343).
func TestTwoRetryAfterHeadersGiveNoWait(t *testing.T) {
	t.Parallel()
	s, _ := server(t, func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Add("Retry-After", "30")
		w.Header().Add("Retry-After", "40")
		w.WriteHeader(http.StatusTooManyRequests)
	})
	_, err := newClient(t, s.URL).Get(context.Background(), "/")
	var e *apis.Error
	if !errors.As(err, &e) || e.Kind != apis.KindRateLimited || e.RetryAfter != nil {
		t.Errorf("two Retry-After headers = %v; want rate_limited with no wait", err)
	}
}

// TestRetryAfterDayNameIsOneOfSeven: a weekday that is not one of the seven names gives no wait (DEC-344).
func TestRetryAfterDayNameIsOneOfSeven(t *testing.T) {
	t.Parallel()
	for _, header := range []string{
		"Xyz, 21 Oct 2015 07:28:00 GMT", "Funday, 06-Nov-94 08:49:37 GMT", "Xyz Nov  6 08:49:37 1994",
	} {
		expectNoRetryAfter(t, header)
	}
}

// TestBodyWithByteOrderMarkIsUpstream: the byte order mark is kept, so the body does not parse (DEC-341).
func TestBodyWithByteOrderMarkIsUpstream(t *testing.T) {
	t.Parallel()
	s, hits := server(t, status(200, nil, "\uFEFF[]"))
	c := newClient(t, s.URL)
	body, err := c.Body(context.Background(), "/")
	if err != nil {
		t.Fatalf("body = %v; want the bytes", err)
	}
	var v []any
	if kindOf(c.Decode(body, &v)) != apis.KindUpstream || hits.Load() != 1 {
		t.Error("body with a byte order mark did not raise upstream after one request")
	}
}
