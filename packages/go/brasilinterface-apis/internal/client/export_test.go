package client

import (
	"fmt"
	"net/http"
	"sync/atomic"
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

// Counted is c with each request it sends counted in n as it is sent, so the attempts Get makes are known when Get
// returns. A server counts what reaches it, which a client that gave up may never have let it.
func Counted(c *Client, n *atomic.Int32) *Client {
	d := *c
	h := *c.http
	h.Transport = counting{base: c.http.Transport, n: n}
	d.http = &h
	return &d
}

type counting struct {
	base http.RoundTripper
	n    *atomic.Int32
}

func (c counting) RoundTrip(r *http.Request) (*http.Response, error) {
	c.n.Add(1)
	resp, err := c.base.RoundTrip(r)
	if err != nil {
		return nil, fmt.Errorf("counted: %w", err)
	}
	return resp, nil
}
