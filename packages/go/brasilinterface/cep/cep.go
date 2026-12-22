// Package cep validates and formats Brazilian postal codes (CEP): 8 digits, shown as 00000-000. Only the shape is
// checked offline. A well-formed CEP may not exist (cep.R4). Generate returns test data only: it may be a CEP in use.
package cep

import (
	"crypto/rand"
	"io"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "ddddd-ddd"

var shape = &norm.Shape{
	Rule: "cep.R1", OtherRule: "cep.R2", LetterRule: "cep.R3",
	Separators: ".- ", Alphabet: check.Decimal, Lengths: []int{8},
}

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	formatted bool
}

// WithFormatted returns the masked form 00000-000 instead of the 8 digits (cep.R7).
func WithFormatted(on bool) GenerateOption {
	return func(o *generateOptions) { o.formatted = on }
}

// IsValid reports whether v is a CEP of 8 digits after normalisation (cep.R1 to R5).
func IsValid(v string) bool {
	_, ok := norm.Canonical(v, shape)
	return ok
}

// Format returns 00000-000. A value that breaks cep.R1 to R3 is invalid_input, with the rule it breaks (cep.R6).
func Format(v string) (string, error) {
	s, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, "cep.format", "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	return check.Mask(mask, s), nil
}

// Generate returns a random 8-digit CEP, canonical unless WithFormatted(true). Test data only (cep.R7).
func Generate(opts ...GenerateOption) string {
	return generateWith(rand.Reader, opts...)
}

// generateWith is Generate with the random source injected, so a test can script the draws.
func generateWith(r io.Reader, opts ...GenerateOption) string {
	o := norm.Options(opts)
	s := check.Chars(r, 8, check.Decimal)
	if o.formatted {
		return check.Mask(mask, s)
	}
	return s
}
