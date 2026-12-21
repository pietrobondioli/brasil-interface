// Package pis validates, formats and generates PIS/PASEP numbers (11 digits, 1 check digit).
// Generate returns test data only: it can belong to a real person.
package pis

import (
	"crypto/rand"
	"io"
	"strconv"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "ddd.ddddd.dd-d"

var shape = norm.Shape{Separators: " .-", Alphabet: check.Decimal, Lengths: []int{11}}

var weights = []int{3, 2, 9, 8, 7, 6, 5, 4, 3, 2}

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	formatted bool
}

// WithFormatted returns the masked form ddd.ddddd.dd-d instead of the 11 digits (pis.R9).
func WithFormatted(on bool) GenerateOption {
	return func(o *generateOptions) { o.formatted = on }
}

// IsValid reports whether v is a valid PIS: 11 digits, the check digit (pis.R3 to pis.R5), not all zeros (pis.R6).
func IsValid(v string) bool {
	s, ok := norm.Canonical(v, shape)
	return ok && valid(s)
}

// Format returns ddd.ddddd.dd-d. It checks the shape only (pis.R7).
func Format(v string) (string, error) {
	s, err := norm.Require("pis.format", v, shape)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, s), nil
}

// Parse returns the 11-digit canonical form. It checks the shape only (pis.R8).
func Parse(v string) (string, error) {
	return norm.Require("pis.parse", v, shape)
}

// Generate returns a random valid PIS, canonical unless WithFormatted(true). Test data only.
func Generate(opts ...GenerateOption) string {
	return generateWith(rand.Reader, opts...)
}

// generateWith is Generate with the random source injected, so a test can script the draws.
func generateWith(r io.Reader, opts ...GenerateOption) string {
	var o generateOptions
	for _, opt := range opts {
		if opt != nil {
			opt(&o)
		}
	}
	s := build(r)
	for !valid(s) {
		s = build(r)
	}
	if o.formatted {
		return check.Mask(mask, s)
	}
	return s
}

func valid(s string) bool {
	return !check.AllSame(s) && check.Mod11(check.WeightedSum(s, weights)) == check.Value(s[10])
}

func build(r io.Reader) string {
	base := check.Chars(r, 10, check.Decimal)
	return base + strconv.Itoa(check.Mod11(check.WeightedSum(base, weights)))
}
