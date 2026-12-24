package client

import (
	"net/http"
	"time"
)

// RetryAfter is retryAfter, and RetryAfterAt is retryAfterAt with the clock fixed. TimeoutOf is the timeout the
// client's HTTP client uses.
var (
	RetryAfter   = retryAfter
	RetryAfterAt = retryAfterAt
)

// TimeoutOf is the timeout of the HTTP client under c.
func TimeoutOf(c *Client) time.Duration {
	return c.http.Timeout
}

// TransportOf is the transport of the HTTP client under c.
func TransportOf(c *Client) http.RoundTripper {
	return c.http.Transport
}
