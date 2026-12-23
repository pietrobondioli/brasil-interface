// Package cnpj validates and formats CNPJ numbers, including the alphanumeric CNPJ (positions 1-12 may
// be letters). Generate returns test data only: it can belong to a real company.
package cnpj

import (
	"crypto/rand"
	"strconv"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "dd.ddd.ddd/dddd-dd"

var shape = &norm.Shape{
	Rule:       "cnpj.R1",
	SymbolRule: "cnpj.R2",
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

// Info is the result of GetInfo.
type Info struct {
	Root        string `json:"root"`
	Branch      string `json:"branch"`
	CheckDigits string `json:"checkDigits"`
}

// IsValid reports whether v is a valid CNPJ: shape (cnpj.R1 to cnpj.R3) and both check digits (cnpj.R5, cnpj.R6).
func IsValid(v string) bool {
	s, ok := norm.Canonical(v, shape)
	return ok && wrongDigitRule(s) == ""
}

// GetInfo returns the root (positions 1-8), branch (9-12) and check digits (13-14) of a valid CNPJ (cnpj.R12).
// The shape is checked first: invalid_input (cnpj.R1). A wrong check digit is invalid_check_digit, with cnpj.R5
// for the first and cnpj.R6 for the second.
func GetInfo(v string) (Info, error) {
	s, err := norm.Require("cnpj.getInfo", v, shape)
	if err != nil {
		return Info{}, err
	}
	if rule := wrongDigitRule(s); rule != "" {
		return Info{}, norm.Fail(
			brasilinterface.KindInvalidCheckDigit, "cnpj.getInfo", "", rule, "check digits do not match",
		)
	}
	return Info{Root: s[:8], Branch: s[8:12], CheckDigits: s[12:]}, nil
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
	o := norm.Options(opts)
	base := check.Chars(rand.Reader, 12, check.AlnumUpper)
	s := base + strconv.Itoa(check.Mod11(check.WeightedSum(base, w1)))
	s += strconv.Itoa(check.Mod11(check.WeightedSum(s, w2)))
	if o.formatted {
		return check.Mask(mask, s)
	}
	return s
}

// wrongDigitRule is the rule of the first wrong check digit: cnpj.R5 for DV1 (position 13), cnpj.R6 for DV2
// (position 14), or "" when both match.
func wrongDigitRule(s string) string {
	if check.Mod11(check.WeightedSum(s, w1)) != check.Value(s[12]) {
		return "cnpj.R5"
	}
	if check.Mod11(check.WeightedSum(s, w2)) != check.Value(s[13]) {
		return "cnpj.R6"
	}
	return ""
}
