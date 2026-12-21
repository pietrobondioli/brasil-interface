// Package cnpj validates and formats CNPJ numbers, including the alphanumeric CNPJ (positions 1-12 may
// be letters). Generate returns test data only: it can belong to a real company.
package cnpj

import (
	"crypto/rand"
	"strconv"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "dd.ddd.ddd/dddd-dd"

var shape = norm.Shape{
	Separators: " ./-",
	Upper:      true,
	Alphabet:   check.AlnumUpper,
	DigitTail:  2,
	Lengths:    []int{14},
}

var (
	w1 = []int{5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2}
	w2 = []int{6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2}
)

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	formatted bool
}

// WithFormatted returns the masked form dd.ddd.ddd/dddd-dd instead of the 14 characters (cnpj.R11).
func WithFormatted(on bool) GenerateOption {
	return func(o *generateOptions) { o.formatted = on }
}

// IsValid reports whether v is a valid CNPJ: shape (cnpj.R1 to cnpj.R3) and both check digits (cnpj.R5, cnpj.R6).
func IsValid(v string) bool {
	s, ok := norm.Canonical(v, shape)
	return ok && checkDigits(s)
}

// Format returns dd.ddd.ddd/dddd-dd. It checks the shape only (cnpj.R9).
func Format(v string) (string, error) {
	s, err := norm.Require("cnpj.format", v, shape)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, s), nil
}

// Parse returns the 14-character canonical form. It checks the shape only (cnpj.R10).
func Parse(v string) (string, error) {
	return norm.Require("cnpj.parse", v, shape)
}

// Generate returns a random valid CNPJ, canonical unless WithFormatted(true). Test data only.
func Generate(opts ...GenerateOption) string {
	var o generateOptions
	for _, opt := range opts {
		if opt != nil {
			opt(&o)
		}
	}
	base := check.Chars(rand.Reader, 12, check.AlnumUpper)
	s := base + strconv.Itoa(check.Mod11(check.WeightedSum(base, w1)))
	s += strconv.Itoa(check.Mod11(check.WeightedSum(s, w2)))
	if o.formatted {
		return check.Mask(mask, s)
	}
	return s
}

// checkDigits reports whether DV1 (position 13) and DV2 (position 14) match (cnpj.R5, cnpj.R6).
func checkDigits(s string) bool {
	dv1 := check.Mod11(check.WeightedSum(s, w1))
	dv2 := check.Mod11(check.WeightedSum(s, w2))
	return dv1 == check.Value(s[12]) && dv2 == check.Value(s[13])
}
