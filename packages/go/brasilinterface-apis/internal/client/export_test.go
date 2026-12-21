package client

import "time"

// RetryAfter is retryAfter, and TimeoutOf is the timeout the client's HTTP client uses.
var RetryAfter = retryAfter

// TimeoutOf is the timeout of the HTTP client under c.
func TimeoutOf(c *Client) time.Duration {
	return c.http.Timeout
}
