// Package brasilinterface holds the one error type of every domain package (conventions C-ERR-3, C-ERR-4).
//
// Use errors.As to read the kind and the function, or errors.Is with a sentinel to test the kind.
package brasilinterface

// Kind is the closed set of error kinds (C-ERR-1).
type Kind string

// The error kinds. The values are the spec's kind names.
const (
	KindInvalidInput      Kind = "invalid_input"
	KindInvalidCheckDigit Kind = "invalid_check_digit"
	KindInvalidArgument   Kind = "invalid_argument"
	KindUnsupported       Kind = "unsupported"
	KindOutOfRange        Kind = "out_of_range"
)

// Error is the error returned by every domain function. Function is the spec id, for example "cpf.format". Field
// names the argument, option or record field that is wrong on invalid_argument. Rule and Field are "" when the
// error does not say (C-ERR-3, C-ERR-4).
type Error struct {
	Kind     Kind
	Function string
	Message  string
	Rule     string
	Field    string
}

// Error returns the message in English.
func (e *Error) Error() string {
	return e.Message
}

// Is reports whether target is an *Error of the same kind, so errors.Is(err, ErrInvalidInput) works.
func (e *Error) Is(target error) bool {
	t, ok := target.(*Error)
	return ok && t.Kind == e.Kind
}

// Sentinels for errors.Is. They match every error of their kind.
var (
	ErrInvalidInput      = &Error{Kind: KindInvalidInput}
	ErrInvalidCheckDigit = &Error{Kind: KindInvalidCheckDigit}
	ErrInvalidArgument   = &Error{Kind: KindInvalidArgument}
	ErrUnsupported       = &Error{Kind: KindUnsupported}
	ErrOutOfRange        = &Error{Kind: KindOutOfRange}
)
