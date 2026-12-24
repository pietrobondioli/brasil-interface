// Package nfekey validates, formats, parses and inspects the access key of an NF-e, an NFC-e or another ENCAT document:
// 44 characters, 43 and a check digit. From July 2026, positions 7 to 18 may be letters. Format and Parse check the
// shape only.
package nfekey

import (
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd"

// shape is the normalisation of R1 to R3. A letter or digit in the wrong place is R4 (layoutOK).
var shape = &norm.Shape{
	Rule: "nfeKey.R4", SymbolRule: "nfeKey.R2", AlphabetRule: "nfeKey.R1", LengthRule: "nfeKey.R1",
	Separators: " ", Upper: true, Alphabet: check.AlnumUpper, Lengths: []int{44},
}

// Info is the result of GetInfo: the fields of a valid NF-e access key (nfeKey.R6, R7).
type Info struct {
	Uf           string `json:"uf"`
	YearMonth    string `json:"yearMonth"`
	Issuer       string `json:"issuer"`
	Model        string `json:"model"`
	Series       string `json:"series"`
	Number       string `json:"number"`
	EmissionType string `json:"emissionType"`
	NumericCode  string `json:"numericCode"`
	CheckDigit   string `json:"checkDigit"`
}

// IsValid reports whether v is an NF-e access key: 44 characters, the layout (R4) and the check digit (R5) right.
func IsValid(v string) bool {
	c, ok := norm.Canonical(v, shape)
	return ok && layoutOK(c) && checkOK(c)
}

// Format groups the 44 characters in fours, separated by spaces (nfeKey.R8). It checks the shape only.
func Format(v string) (string, error) {
	c, err := canonical("nfeKey.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the 44-character canonical form (nfeKey.R9). It checks the shape only.
func Parse(v string) (string, error) {
	return canonical("nfeKey.parse", v)
}

// GetInfo returns the fields of a valid NF-e access key. A wrong shape is invalid_input; a wrong check digit is
// invalid_check_digit (nfeKey.R5).
func GetInfo(v string) (Info, error) {
	c, err := canonical("nfeKey.getInfo", v)
	if err != nil {
		return Info{}, err
	}
	if !checkOK(c) {
		return Info{}, norm.Fail(
			brasilinterface.KindInvalidCheckDigit, "nfeKey.getInfo", "", "nfeKey.R5", "check digit does not match",
		)
	}
	return Info{
		Uf:           c[0:2],
		YearMonth:    "20" + c[2:4] + "-" + c[4:6],
		Issuer:       c[6:20],
		Model:        c[20:22],
		Series:       c[22:25],
		Number:       c[25:34],
		EmissionType: c[34:35],
		NumericCode:  c[35:43],
		CheckDigit:   c[43:44],
	}, nil
}

// canonical is the 44 characters of v. A value of the wrong shape is invalid_input with the rule it breaks: R1 for
// the length, R2 for a symbol, R4 for a letter or digit in the wrong place.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	if !layoutOK(c) {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "nfeKey.R4", "value has the wrong shape")
	}
	return c, nil
}

// layoutOK reports whether positions 1-6 and 19-44 are digits (nfeKey.R4). Positions 7-18 are letters or digits,
// which the alphabet already allows.
func layoutOK(c string) bool {
	return norm.Digits(c[:6]) && norm.Digits(c[18:])
}

// checkOK reports whether position 44 is the check digit of the first 43 characters (nfeKey.R5).
func checkOK(c string) bool {
	return check.Value(c[43]) == check.KeyCheckDigit(c[:43])
}
