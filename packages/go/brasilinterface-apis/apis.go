package brasilinterfaceapis

import "time"

// Option sets one client option of a call (C-NET-2). Apply lets a function's own option take it too (C-NET-5):
// cep.GetAddressInfoOption accepts an Option.
type Option func(*Config)

// Apply sets the client option in c.
func (o Option) Apply(c *Config) {
	if o != nil {
		o(c)
	}
}

// Config holds the client options the options set. A nil field keeps the default.
type Config struct {
	BaseURL   *string
	Timeout   *time.Duration
	UserAgent *string
}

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

// Error is the failure of a call (C-ERR-3). Use errors.As to read its Kind and Function. Field names the argument
// or option of invalid_argument and invalid_input. RetryAfter is set on rate_limited when the API says how long to
// wait.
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
	return ok && t != nil && e != nil && t.Kind == e.Kind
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

// WithBaseUrl sets the root of the API, to use a proxy or a test server. The default is the public host.
func WithBaseUrl(v string) Option {
	return func(c *Config) { c.BaseURL = &v }
}

// WithTimeout sets the time for each request, body included. The default is 10 seconds; 0 or less is invalid_argument.
func WithTimeout(d time.Duration) Option {
	return func(c *Config) { c.Timeout = &d }
}

// WithUserAgent sets the User-Agent header. The default is brasil-interface with the version.
func WithUserAgent(v string) Option {
	return func(c *Config) { c.UserAgent = &v }
}
