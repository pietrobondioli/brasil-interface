// Package brasilinterfaceapis is the client of the public Brazilian APIs this module covers: bcbsgs (Banco Central
// time series) and ibge (localities and CNAE). Every call takes the same options. A failure is an *Error with a Kind
// (C-ERR-2).
package brasilinterfaceapis

import (
	"time"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

// Option sets one option of a call (C-NET-2).
type Option = client.Option

// Error is the failure of a call (C-ERR-3). Use errors.As to read its Kind and Function.
type Error = client.Error

// Kind is the kind of an error (C-ERR-2).
type Kind = client.Kind

// The error kinds.
const (
	KindNetwork         = client.KindNetwork
	KindTimeout         = client.KindTimeout
	KindNotFound        = client.KindNotFound
	KindRateLimited     = client.KindRateLimited
	KindUpstream        = client.KindUpstream
	KindInvalidArgument = client.KindInvalidArgument
	KindInvalidInput    = client.KindInvalidInput
)

// Sentinels for errors.Is. They match every error of their kind.
var (
	ErrNetwork         = client.ErrNetwork
	ErrTimeout         = client.ErrTimeout
	ErrNotFound        = client.ErrNotFound
	ErrRateLimited     = client.ErrRateLimited
	ErrUpstream        = client.ErrUpstream
	ErrInvalidArgument = client.ErrInvalidArgument
	ErrInvalidInput    = client.ErrInvalidInput
)

// WithBaseUrl sets the root of the API, to use a proxy or a test server. The default is the public host.
func WithBaseUrl(v string) Option {
	return func(c *client.Config) { c.BaseURL = &v }
}

// WithTimeout sets the time for each request, body included. The default is 10 seconds; 0 or less is invalid_argument.
func WithTimeout(d time.Duration) Option {
	return func(c *client.Config) { c.Timeout = &d }
}

// WithUserAgent sets the User-Agent header. The default is brasil-interface with the version.
func WithUserAgent(v string) Option {
	return func(c *client.Config) { c.UserAgent = &v }
}
