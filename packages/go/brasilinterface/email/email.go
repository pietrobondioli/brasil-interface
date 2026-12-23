// Package email checks e-mail addresses by the WHATWG syntax. It is a syntax check only: it does not query DNS or
// mailboxes (email.R12).
package email

import (
	"regexp"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// address is the WHATWG "valid e-mail address" expression, as in the source (email.R3). Only ASCII is accepted
// (email.R8). The backtick sits in a concatenation because a raw string literal cannot hold one.
var address = regexp.MustCompile(
	`^[a-zA-Z0-9.!#$%&'*+/=?^_` + "`" + `{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?` +
		`(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$`,
)

// IsValid reports whether v is an e-mail address by the WHATWG syntax (email.R1 to R12). A value over 256 code
// points is false before any trim (email.R2).
func IsValid(v string) bool {
	s, ok := norm.Bounded(v)
	return ok && address.MatchString(s)
}
