// Package client is the HTTP side of the apis: the options of a call, the GET with its retries, and the reading
// of replies (conventions C-NET-1 to C-NET-3).
package client

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"regexp"
	"strconv"
	"strings"
	"time"
)

const (
	defaultTimeout = 10 * time.Second
	longestTimeout = 365 * 24 * time.Hour // the HTTP client adds the timeout to a clock; a longer one overflows
	userAgent      = "brasil-interface/0.1.0"
)

// transport opens one connection for each request: a request on a kept one can be sent again by net/http itself,
// which breaks the retry count of C-NET-3. It is not http.DefaultTransport, which a program may replace.
var transport = &http.Transport{Proxy: http.ProxyFromEnvironment, DisableKeepAlives: true}

// waits are the pauses before the first and the second retry (C-NET-3).
var waits = [...]time.Duration{time.Second, 2 * time.Second}

// Kind is the kind of an error (C-ERR-2).
type Kind string

// The error kinds. The values are the spec's kind names.
const (
	KindNetwork         Kind = "network"
	KindTimeout         Kind = "timeout"
	KindNotFound        Kind = "not_found"
	KindRateLimited     Kind = "rate_limited"
	KindUpstream        Kind = "upstream"
	KindInvalidArgument Kind = "invalid_argument"
	KindInvalidInput    Kind = "invalid_input"
)

// Error is the failure of a call (C-ERR-3). Function is the spec id, such as ibge.listStates. Field names the
// argument or option of invalid_argument and invalid_input. Rule and Field are "" when the error does not say.
// RetryAfter is set on rate_limited when the API says how long to wait.
type Error struct {
	Kind       Kind
	Function   string
	Message    string
	Rule       string
	Field      string
	RetryAfter *time.Duration
}

// Error returns the message in English.
func (e *Error) Error() string {
	return e.Message
}

// Is reports whether target is an *Error of the same kind, so errors.Is(err, ErrNotFound) works.
func (e *Error) Is(target error) bool {
	t, ok := target.(*Error)
	return ok && t.Kind == e.Kind
}

// Sentinels for errors.Is. They match every error of their kind.
var (
	ErrNetwork         = &Error{Kind: KindNetwork}
	ErrTimeout         = &Error{Kind: KindTimeout}
	ErrNotFound        = &Error{Kind: KindNotFound}
	ErrRateLimited     = &Error{Kind: KindRateLimited}
	ErrUpstream        = &Error{Kind: KindUpstream}
	ErrInvalidArgument = &Error{Kind: KindInvalidArgument}
	ErrInvalidInput    = &Error{Kind: KindInvalidInput}
)

// Config holds what the options set. A nil field keeps the default.
type Config struct {
	BaseURL   *string
	Timeout   *time.Duration
	UserAgent *string
}

// Option sets one field of Config (C-NET-2).
type Option func(*Config)

// Client is the settings and HTTP client of one call. function is the spec id its errors carry.
type Client struct {
	function  string
	baseURL   string
	userAgent string
	http      *http.Client
}

// Reply is a 2xx or a 404 answer. A 404 is a reply here, because some APIs say something in its body.
type Reply struct {
	NotFound bool
	Body     []byte
}

// New is the client of one call, with the options applied. A nil ctx and a timeout of 0 or less are
// invalid_argument; a timeout longer than a year is cut to a year.
func New(ctx context.Context, function, defaultBaseURL string, opts []Option) (*Client, error) {
	if ctx == nil {
		return nil, Refuse(function, KindInvalidArgument, "ctx", "ctx is nil")
	}
	var cfg Config
	for _, opt := range opts {
		if opt != nil {
			opt(&cfg)
		}
	}
	return cfg.client(function, defaultBaseURL)
}

// client is the client the options describe. Each option is checked here.
func (cfg *Config) client(function, defaultBaseURL string) (*Client, error) {
	timeout := valueOr(cfg.Timeout, defaultTimeout)
	if timeout <= 0 {
		return nil, Refuse(function, KindInvalidArgument, "timeout", "timeout must be above 0")
	}
	base := valueOr(cfg.BaseURL, defaultBaseURL)
	if !absoluteHTTP(base) {
		return nil, Refuse(function, KindInvalidArgument, "baseUrl", "baseUrl must be an absolute http or https URL")
	}
	agent := valueOr(cfg.UserAgent, userAgent)
	if strings.Trim(agent, " ") == "" || !asciiFrom(' ', agent) {
		return nil, Refuse(function, KindInvalidArgument, "userAgent", "userAgent must be printable ASCII")
	}
	return &Client{
		function:  function,
		baseURL:   strings.TrimSuffix(base, "/"),
		userAgent: agent,
		http: &http.Client{
			Transport:     transport,
			Timeout:       min(timeout, longestTimeout),
			CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse },
		},
	}, nil
}

// valueOr is the value v points to, or def for nil.
func valueOr[T any](v *T, def T) T {
	if v == nil {
		return def
	}
	return *v
}

// absoluteHTTP reports whether v is an absolute http or https URL with a host and no query or fragment (C-NET-2).
// url.Parse keeps a bare "?" as ForceQuery and drops a bare "#", so the check is on the text.
func absoluteHTTP(v string) bool {
	u, err := url.Parse(v)
	return err == nil && asciiFrom('!', v) && !strings.ContainsAny(v, "?#") &&
		(u.Scheme == "http" || u.Scheme == "https") && u.Hostname() != "" && realPort(u.Port())
}

// realPort reports whether port is empty, for the default one, or 1 to 65535.
func realPort(port string) bool {
	n, err := strconv.ParseUint(port, 10, 16)
	return port == "" || err == nil && n > 0
}

// asciiFrom reports whether every byte of v is from first to "~". A line break could start another header.
func asciiFrom(first byte, v string) bool {
	for i := range len(v) {
		if v[i] < first || v[i] > '~' {
			return false
		}
	}
	return true
}

// Refuse is the error of a bad argument or option, found before any request.
func Refuse(function string, kind Kind, field, message string) *Error {
	return &Error{Kind: kind, Function: function, Message: message, Field: field}
}

// Error is an error of this call.
func (c *Client) Error(kind Kind, message string) *Error {
	return &Error{Kind: kind, Function: c.function, Message: message}
}

// Shape is the upstream error of a reply that does not have the expected shape.
func (c *Client) Shape() *Error {
	return c.Error(KindUpstream, "the reply has an unknown shape")
}

// Get sends GET path, retrying as C-NET-3 says. A cancelled context is not retried.
func (c *Client) Get(ctx context.Context, path string) (Reply, error) {
	for try := 0; ; try++ {
		reply, retry, err := c.request(ctx, path)
		if err == nil || !retry || try == len(waits) {
			return reply, err
		}
		if !pause(ctx, waits[try]) {
			return Reply{}, err
		}
	}
}

// pause waits d, or until ctx ends. It reports whether the wait ran out.
func pause(ctx context.Context, d time.Duration) bool {
	select {
	case <-ctx.Done():
		return false
	case <-time.After(d):
		return true
	}
}

// request is one try. The flag says whether another try can help.
func (c *Client) request(ctx context.Context, path string) (Reply, bool, error) {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, c.baseURL+path, http.NoBody)
	if err != nil {
		return Reply{}, false, c.noReply(err)
	}
	req.Header.Set("User-Agent", c.userAgent)
	resp, err := c.http.Do(req)
	if err != nil {
		return Reply{}, true, c.noReply(err)
	}
	defer func() { _ = resp.Body.Close() }()
	return c.reply(resp)
}

// reply reads a 2xx or 404 reply, or makes the error of any other status. The flag says whether another try can
// help: only 502, 503 and 504 can (C-NET-3).
func (c *Client) reply(resp *http.Response) (Reply, bool, error) {
	status := resp.StatusCode
	switch {
	case status == http.StatusTooManyRequests:
		e := c.Error(KindRateLimited, "HTTP 429")
		e.RetryAfter = retryAfter(resp.Header.Get("Retry-After"))
		return Reply{}, false, e
	case status == http.StatusNotFound || (status >= 200 && status < 300):
		body, err := io.ReadAll(resp.Body)
		if err != nil {
			return Reply{}, true, c.noReply(err)
		}
		return Reply{NotFound: status == http.StatusNotFound, Body: body}, false, nil
	default:
		retry := status == http.StatusBadGateway || status == http.StatusServiceUnavailable ||
			status == http.StatusGatewayTimeout
		return Reply{}, retry, c.Error(KindUpstream, fmt.Sprintf("HTTP %d", status))
	}
}

// noReply is the error of a request that got no reply: timeout when the time ran out, else network.
func (c *Client) noReply(err error) *Error {
	var netErr net.Error
	if errors.As(err, &netErr) && netErr.Timeout() {
		return c.Error(KindTimeout, err.Error())
	}
	return c.Error(KindNetwork, err.Error())
}

// Body is the body of a 2xx reply. A 404 is not_found.
func (c *Client) Body(ctx context.Context, path string) ([]byte, error) {
	reply, err := c.Get(ctx, path)
	if err != nil {
		return nil, err
	}
	if reply.NotFound {
		return nil, c.Error(KindNotFound, "HTTP 404")
	}
	return reply.Body, nil
}

// Decode reads body as JSON into v. A body of another shape is upstream.
func (c *Client) Decode(body []byte, v any) error {
	if err := json.Unmarshal(body, v); err != nil {
		return c.Shape()
	}
	return nil
}

// List decodes body as a JSON list and converts each record with conv. A null list, or a record conv refuses,
// is upstream.
func List[R, T any](c *Client, body []byte, conv func(R) (T, bool)) ([]T, error) {
	var raw []R
	if err := c.Decode(body, &raw); err != nil {
		return nil, err
	}
	if raw == nil {
		return nil, c.Shape()
	}
	out := make([]T, 0, len(raw))
	for _, r := range raw {
		v, ok := conv(r)
		if !ok {
			return nil, c.Shape()
		}
		out = append(out, v)
	}
	return out, nil
}

// One decodes body as one JSON record and converts it. A null record, or one conv refuses, is upstream.
func One[R, T any](c *Client, body []byte, conv func(R) (T, bool)) (*T, error) {
	var raw *R
	if err := c.Decode(body, &raw); err != nil {
		return nil, err
	}
	if raw == nil {
		return nil, c.Shape()
	}
	v, ok := conv(*raw)
	if !ok {
		return nil, c.Shape()
	}
	return &v, nil
}

// retryAfter reads a Retry-After header: delta-seconds up to 2^31 - 1, or an HTTP date, which gives the time until
// it. Spaces and tabs around the value are not part of it. A date in the past gives 0, and text in neither form
// gives nil (C-NET-3).
func retryAfter(header string) *time.Duration {
	v := strings.Trim(header, " \t")
	if secs, err := strconv.ParseUint(v, 10, 31); err == nil {
		d := time.Duration(secs) * time.Second
		return &d
	}
	when, ok := httpDate(v)
	if !ok {
		return nil
	}
	d := max(time.Until(when), 0)
	return &d
}

// The three forms of an HTTP date (RFC 9110, section 5.6.7). Only the second has a two-digit year. The names are
// English and the forms are exact, so no locale or time zone is read.
var httpDates = [...]*regexp.Regexp{
	regexp.MustCompile(`^[A-Z][a-z]{2}, (?P<day>\d{2}) (?P<month>[A-Z][a-z]{2}) (?P<year>\d{4}) ` +
		`(?P<time>\d{2}:\d{2}:\d{2}) GMT$`),
	regexp.MustCompile(`^[A-Z][a-z]{5,8}, (?P<day>\d{2})-(?P<month>[A-Z][a-z]{2})-(?P<year>\d{2}) ` +
		`(?P<time>\d{2}:\d{2}:\d{2}) GMT$`),
	regexp.MustCompile(`^[A-Z][a-z]{2} (?P<month>[A-Z][a-z]{2}) (?P<day>[ \d]\d) ` +
		`(?P<time>\d{2}:\d{2}:\d{2}) (?P<year>\d{4})$`),
}

// httpDate is the instant of an HTTP date in UTC, or false for text in none of the three forms. time.Parse checks
// the day against the month, so 31 February is false.
func httpDate(v string) (time.Time, bool) {
	for _, re := range httpDates {
		m := re.FindStringSubmatch(v)
		if m == nil {
			continue
		}
		part := func(name string) string { return m[re.SubexpIndex(name)] }
		year := part("year")
		if len(year) == 2 {
			year = strconv.Itoa(fullYear(year))
		}
		when, err := time.Parse("_2 Jan 2006 15:04:05", part("day")+" "+part("month")+" "+year+" "+part("time"))
		return when, err == nil
	}
	return time.Time{}, false
}

// fullYear is a two-digit year in this century, or in the last one when that would be more than 50 years ahead.
func fullYear(yy string) int {
	now := time.Now().UTC().Year()
	n, _ := strconv.Atoi(yy) // the regular expression made it two digits
	near := now - now%100 + n
	if near > now+50 {
		return near - 100
	}
	return near
}

// Trim is v without the C-NORM-2 spaces at its ends. Unlike strings.TrimSpace it keeps U+FEFF and U+001C to U+001F.
func Trim(v string) string {
	return strings.TrimFunc(v, isWhiteSpace)
}

func isWhiteSpace(r rune) bool {
	switch {
	case r >= 0x09 && r <= 0x0d, r == 0x20, r == 0x85, r == 0xa0, r == 0x1680,
		r >= 0x2000 && r <= 0x200a, r == 0x2028, r == 0x2029, r == 0x202f, r == 0x205f, r == 0x3000:
		return true
	}
	return false
}
