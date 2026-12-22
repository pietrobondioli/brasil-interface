// Package ie validates, formats and parses state registrations (inscrição estadual). Only SP has rules so far;
// every other UF is unsupported (ie.R1).
package ie

import (
	"errors"
	"strings"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// shape is what normalisation keeps: separators . - / and space, upper case, 12 or 13 characters (ie.R2, R6).
var shape = &norm.Shape{
	Rule:       "ie.R2",
	Separators: " ./-",
	Upper:      true,
	Alphabet:   check.AlnumUpper,
	Lengths:    []int{12, 13},
}

var (
	w1 = []int{1, 3, 4, 5, 6, 7, 8, 10}
	w2 = []int{3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2}
)

// Mode is how strictly the variants are read (C-MODE-1). The zero value is the default, permissive.
type Mode struct{ name string }

// The values of Mode.
var (
	ModePermissive = Mode{"permissive"}
	ModeStrict     = Mode{"strict"}
)

// IsValidOption configures IsValid.
type IsValidOption func(*isValidOptions)

type isValidOptions struct {
	mode Mode
}

// WithMode sets the variant mode. Both modes give the same answer for SP (ie.R8).
func WithMode(m Mode) IsValidOption {
	return func(o *isValidOptions) { o.mode = m }
}

// IsValid reports whether value is a valid state registration of uf: the shape, and both check digits for the
// commercial form (ie.R2 to R5). A bad value is false. The UF is checked first (ie.R1).
func IsValid(value, uf string, opts ...IsValidOption) (bool, error) {
	_ = norm.Options(opts) // both modes give the same answer (ie.R8)
	s, err := normalise("ie.isValid", value, uf)
	if errors.Is(err, brasilinterface.ErrInvalidInput) {
		return false, nil
	}
	if err != nil {
		return false, err
	}
	first := digitOK(s, w1, 8)
	rural := strings.HasPrefix(s, "P")
	return first && (rural || digitOK(s, w2, 11)), nil
}

// Format returns the display form: 110.042.490.114, or P-01100424.3/002 for a rural producer. It checks the
// shape only (ie.R7, R9).
func Format(value, uf string) (string, error) {
	s, err := normalise("ie.format", value, uf)
	if err != nil {
		return "", err
	}
	pattern := "ddd.ddd.ddd.ddd"
	if strings.HasPrefix(s, "P") {
		pattern = "d-dddddddd.d/ddd"
	}
	return check.Mask(pattern, s), nil
}

// Parse returns the canonical form: no separators, upper case (ie.R6). It checks the shape only (ie.R9).
func Parse(value, uf string) (string, error) {
	return normalise("ie.parse", value, uf)
}

// normalise is the canonical SP registration: 12 digits, or P and 12 digits. The UF comes before the value
// (C-SIG-12).
func normalise(fn, value, uf string) (string, error) {
	code, err := norm.UF(fn, uf)
	if err != nil {
		return "", err
	}
	if code != "SP" {
		return "", norm.Fail(brasilinterface.KindUnsupported, fn, "", "ie.R1", "only SP has rules")
	}
	s, err := norm.Require(fn, value, shape)
	if err != nil {
		return "", err
	}
	number := strings.TrimPrefix(s, "P")
	if len(number) != 12 || !norm.Digits(number) {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "ie.R2", "value has the wrong shape")
	}
	return s, nil
}

// digitOK reports whether the digit at target is the weighted sum mod 11, mod 10 (ie.R3 to R5). The P, when
// there is one, has no weight: the check reads the 12 digits.
func digitOK(s string, w []int, target int) bool {
	number := strings.TrimPrefix(s, "P")
	return check.Value(number[target]) == check.WeightedSum(number, w)%11%10
}
