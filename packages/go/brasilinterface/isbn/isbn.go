// Package isbn checks the ISBN-13 (isbn.R1 to R8): 13 digits, with the GS1 prefix 978 or 979 and the check digit right.
// ISBN-10 is out (DEC-115).
package isbn

import (
	"strings"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info holds the parts of a valid ISBN-13 (R8).
type Info struct {
	Canonical  string `json:"canonical"`
	Prefix     string `json:"prefix"`
	CheckDigit string `json:"checkDigit"`
}

// The hyphen and the space are separators (C-NORM-3). Thirteen digits remain (R1, R2).
var shape = &norm.Shape{
	Separators: "- ", Alphabet: check.Decimal, Lengths: []int{13}, Rule: "isbn.R1",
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

// Format returns the 13 digits with no hyphens. It does not check the prefix or the check digit (C-SIG-2).
func Format(v string) (string, error) {
	return norm.Require("isbn.format", v, shape)
}

// Parse returns the 13-digit canonical form. It does not check the prefix or the check digit (C-SIG-2).
func Parse(v string) (string, error) {
	return norm.Require("isbn.parse", v, shape)
}

// GetInfo returns the canonical form, prefix and check digit of a valid ISBN-13. A wrong shape or prefix is
// invalid_input (isbn.R1, isbn.R3); a right prefix with a wrong check digit is invalid_check_digit (isbn.R4).
func GetInfo(v string) (Info, error) {
	c, err := norm.Require("isbn.getInfo", v, shape)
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
