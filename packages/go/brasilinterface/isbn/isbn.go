// Package isbn checks the ISBN-13 (isbn.R1 to R8): 13 digits, with the GS1 prefix 978 or 979 and the check digit right.
// ISBN-10 is out (DEC-115).
package isbn

import (
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info holds the parts of a valid ISBN-13 (R8).
type Info struct {
	Canonical  string `json:"canonical"`
	Prefix     string `json:"prefix"`
	CheckDigit string `json:"checkDigit"`
}

// The hyphen and the space are separators (C-NORM-3). Thirteen digits remain (R1, R2).
var shape = &norm.Shape{
	Separators:   "- ",
	Alphabet:     check.Decimal,
	Lengths:      []int{13},
	Rule:         "isbn.R1",
	SymbolRule:   "isbn.R2",
	AlphabetRule: "isbn.R2",
}

// weights are 1 and 3 alternating from the left, over the first 12 digits (R4).
var weights = []int{1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3}

// prefixOK holds for the two GS1 prefixes of the ISBN system, 978 and 979 (R3).
func prefixOK(c string) bool {
	return strings.HasPrefix(c, "978") || strings.HasPrefix(c, "979")
}

// checkOK holds when the 13th digit is (10 - S mod 10) mod 10 of the first 12, so a zero sum gives 0 (R4).
func checkOK(c string) bool {
	return check.Value(c[12]) == (10-check.WeightedSum(c, weights)%10)%10
}

// IsValid reports whether v is an ISBN-13 with a GS1 prefix of 978 or 979 and the right check digit. A bad value gives
// false.
func IsValid(v string) bool {
	c, ok := norm.Canonical(v, shape)
	return ok && prefixOK(c) && checkOK(c)
}

// require is norm.Require with the rule the value breaks: R2 for a character that is no digit or separator, else R1.
func require(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		reason := norm.Reason(v, shape)
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", reason, "value has the wrong shape")
	}
	return c, nil
}

// checked is require plus the prefix check (R3): invalid_input for a prefix other than 978 or 979.
func checked(fn, v string) (string, error) {
	c, err := require(fn, v)
	if err != nil {
		return "", err
	}
	if !prefixOK(c) {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "isbn.R3", "prefix is not 978 or 979")
	}
	return c, nil
}

// Format returns the 13 digits with no hyphens. It checks the prefix (R3), not the check digit (C-SIG-2).
func Format(v string) (string, error) {
	return checked("isbn.format", v)
}

// Parse returns the 13-digit canonical form. It checks the prefix (R3), not the check digit (C-SIG-2).
func Parse(v string) (string, error) {
	return checked("isbn.parse", v)
}

// GetInfo returns the canonical form, prefix and check digit of a valid ISBN-13. A wrong shape or prefix is
// invalid_input (isbn.R1, isbn.R2, isbn.R3); a right prefix with a wrong check digit is invalid_check_digit (isbn.R4).
func GetInfo(v string) (Info, error) {
	c, err := require("isbn.getInfo", v)
	if err != nil {
		return Info{}, err
	}
	if !prefixOK(c) {
		msg := "prefix is not 978 or 979"
		return Info{}, norm.Fail(brasilinterface.KindInvalidInput, "isbn.getInfo", "", "isbn.R3", msg)
	}
	if !checkOK(c) {
		msg := "wrong check digit"
		return Info{}, norm.Fail(brasilinterface.KindInvalidCheckDigit, "isbn.getInfo", "", "isbn.R4", msg)
	}
	return Info{Canonical: c, Prefix: c[:3], CheckDigit: c[12:]}, nil
}
