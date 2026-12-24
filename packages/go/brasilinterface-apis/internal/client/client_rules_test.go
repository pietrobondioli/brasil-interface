package client_test

import (
	"io"
	"net/http"
	"strings"
	"testing"
	"time"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

// maxBody is the 32 MiB limit of DEC-340, after any gzip the HTTP library undoes.
const maxBody = 32 << 20

func TestBodyOverTheLimitIsUpstreamWithoutRetry(t *testing.T) { // DEC-340
	t.Parallel()
	big := "[" + strings.Repeat(" ", maxBody-1) + "]" // one byte over the limit
	for _, code := range []int{http.StatusOK, http.StatusNotFound} {
		s, hits := server(t, status(code, nil, big))
		_, err := newClient(t, s.URL).Body(t.Context(), "/")
		if kindOf(err) != apis.KindUpstream || hits.Load() != 1 {
			t.Errorf("status %d: body of %d bytes = %v after %d requests; want upstream after 1",
				code, len(big), err, hits.Load())
		}
	}
}

func TestBodyOfExactlyTheLimitIsRead(t *testing.T) { // DEC-340
	t.Parallel()
	big := "[" + strings.Repeat(" ", maxBody-2) + "]"
	s, hits := server(t, status(http.StatusOK, nil, big))
	body, err := newClient(t, s.URL).Body(t.Context(), "/")
	if err != nil || len(body) != len(big) || hits.Load() != 1 {
		t.Errorf("body of exactly %d bytes: got %d bytes, %v, after %d requests; want all of it, once",
			len(big), len(body), err, hits.Load())
	}
}

func TestValidJSONBodyOf11MiBIsReadInFull(t *testing.T) { // DEC-340
	t.Parallel()
	big := "[" + strings.Repeat(" ", 11<<20) + "]"
	s, hits := server(t, status(http.StatusOK, nil, big))
	body, err := newClient(t, s.URL).Body(t.Context(), "/")
	if err != nil || len(body) != len(big) || hits.Load() != 1 {
		t.Errorf("valid JSON of %d bytes: got %d bytes, %v, after %d requests; want all of it, once",
			len(big), len(body), err, hits.Load())
	}
}

func TestRetryAfterIsRoundedUpToAWholeSecond(t *testing.T) { // C-NET-3
	t.Parallel()
	now := time.Date(2015, 10, 21, 7, 27, 59, 700000000, time.UTC)
	if got := client.RetryAfterAt("Wed, 21 Oct 2015 07:28:29 GMT", now); got == nil || *got != 30*time.Second {
		t.Errorf("a date 29.3 s away = %v; want 30s", got)
	}
	now = time.Date(2015, 10, 21, 7, 28, 0, 0, time.UTC)
	if got := client.RetryAfterAt("Wed, 21 Oct 2015 07:28:30 GMT", now); got == nil || *got != 30*time.Second {
		t.Errorf("a date 30 s away = %v; want 30s", got)
	}
}

func TestYearZeroIsNoRetryAfter(t *testing.T) { // C-NET-3
	t.Parallel()
	for _, header := range []string{"Sat, 01 Jan 0000 00:00:00 GMT", "Sat Jan  1 00:00:00 0000"} {
		if got := client.RetryAfter(header); got != nil {
			t.Errorf("retryAfter(%q) = %v; want none", header, *got)
		}
	}
}

func TestBodyThatIsNotUTF8IsUpstreamWithoutRetry(t *testing.T) { // DEC-341
	t.Parallel()
	s, hits := server(t, status(http.StatusOK, nil, "[\"\xff\"]"))
	_, err := newClient(t, s.URL).Body(t.Context(), "/")
	if kindOf(err) != apis.KindUpstream || hits.Load() != 1 {
		t.Errorf("body that is not UTF-8 = %v after %d requests; want upstream after 1", err, hits.Load())
	}
}

func TestRetryAfterDateIsWholeSecondsAndCapped(t *testing.T) { // DEC-343
	t.Parallel()
	ahead := time.Now().Add(5 * time.Minute).UTC().Format(http.TimeFormat)
	got := client.RetryAfter(ahead)
	if got == nil || got.Milliseconds()%1000 != 0 || got.Seconds() < 290 {
		t.Errorf("retryAfter(%q) = %v; want whole seconds of about 300", ahead, got)
	}
	for _, header := range []string{"2147483648", "Sun, 06 Nov 9999 08:49:37 GMT"} {
		if got := client.RetryAfter(header); got != nil {
			t.Errorf("retryAfter(%q) = %v; want none above the cap", header, *got)
		}
	}
}

func TestLeapSecondIsNoWait(t *testing.T) { // DEC-344
	t.Parallel()
	for _, header := range []string{"Sun, 06 Nov 1994 08:49:60 GMT", "Sun Nov  6 08:49:60 1994"} {
		if got := client.RetryAfter(header); got != nil {
			t.Errorf("retryAfter(%q) = %v; want none", header, *got)
		}
	}
}

func TestBaseURLCharactersReachTheServiceAsGiven(t *testing.T) { // DEC-348
	t.Parallel()
	for _, path := range []string{"/a{b}|c^d`e\"f<g>hi", "/p%zz"} {
		got := make(chan string, 1)
		s, _ := server(t, func(w http.ResponseWriter, r *http.Request) {
			got <- r.URL.Path
			_, _ = io.WriteString(w, "[]")
		})
		c := newClient(t, s.URL+path)
		if _, err := c.Get(t.Context(), "/x"); err != nil {
			t.Errorf("baseUrl %q: %v", path, err)
			continue
		}
		if p := <-got; p != path+"/x" {
			t.Errorf("baseUrl %q reached the service as %q", path, p)
		}
	}
}

func TestUnderscoreHostAndIPv6LiteralAreAccepted(t *testing.T) { // DEC-350
	t.Parallel()
	for _, base := range []string{"http://my_host.example:8080", "http://[::1]:8080"} {
		if _, err := newWithBase(base); err != nil {
			t.Errorf("baseUrl %q refused: %v", base, err)
		}
	}
}

func TestOverCapCountsInvalidBytesOnce(t *testing.T) { // DEC-345
	t.Parallel()
	if !client.OverCap(strings.Repeat("\xff", 257)) || client.OverCap(strings.Repeat("\xff", 256)) {
		t.Error("257 invalid bytes must be over the cap, 256 must not")
	}
	if !client.OverCap(strings.Repeat("é", 256) + "\xff") {
		t.Error("256 characters and one invalid byte must be over the cap")
	}
}

func TestNonASCIISchemeIsRefused(t *testing.T) { // DEC-349
	t.Parallel()
	for _, base := range []string{"https://\u017f.example", "https://\u212a.example"} {
		if _, err := newWithBase(base); kindOf(err) != apis.KindInvalidArgument {
			t.Errorf("baseUrl %q = %v; want invalid_argument", base, err)
		}
	}
}
