// Package cep validates and formats Brazilian postal codes (CEP): 8 digits, shown as 00000-000. Only the shape is
// checked offline. A well-formed CEP may not exist (cep.R4). Generate returns test data only: it may be a CEP in use.
package cep

import (
	"crypto/rand"
	"io"
	"slices"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "ddddd-ddd"

var shape = &norm.Shape{
	Rule: "cep.R1", SymbolRule: "cep.R2", AlphabetRule: "cep.R3",
	Separators: ".- ", Alphabet: check.Decimal, Lengths: []int{8},
}

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	formatted bool
}

// State is the UF that owns a CEP's range (cep.R19).
type State struct {
	Uf string `json:"uf"`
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

// canonical is the 8-digit form of v for fn. A value that breaks cep.R1 to R3 is invalid_input, with the rule it
// breaks (cep.R6).
func canonical(fn, v string) (string, error) {
	s, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	return s, nil
}

// Format returns 00000-000. A value that breaks cep.R1 to R3 is invalid_input, with the rule it breaks (cep.R6).
func Format(v string) (string, error) {
	s, err := canonical("cep.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, s), nil
}

// Parse returns the canonical form of a CEP: 8 digits, no mask. A value of the wrong shape is invalid_input, with
// the rule it breaks (cep.R1 to R3).
func Parse(v string) (string, error) {
	return canonical("cep.parse", v)
}

// GetState returns the UF that owns the CEP's range (cep.R19). A value of the wrong shape is invalid_input
// (cep.R1 to R3); 00000000 to 00999999 is out_of_range (cep.R21); a CEP in a range with no UF is unsupported
// (cep.R20).
func GetState(v string) (State, error) {
	s, err := canonical("cep.getState", v)
	if err != nil {
		return State{}, err
	}
	if s < "01000000" {
		return State{}, norm.Fail(
			brasilinterface.KindOutOfRange, "cep.getState", "", "cep.R21", "00000000 to 00999999 is out of range",
		)
	}
	// The table covers 01000000 to 99999999 with no gap (cep.R22), so one row always matches.
	i := slices.IndexFunc(cepRanges, func(r cepRangesRow) bool { return r.start <= s && s <= r.end })
	if cepRanges[i].uf == "" {
		return State{}, norm.Fail(
			brasilinterface.KindUnsupported, "cep.getState", "", "cep.R20", "no UF for this CEP range",
		)
	}
	return State{Uf: cepRanges[i].uf}, nil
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
