// Package gtin checks the GTIN, the global trade item number (gtin.R1 to R6): 8, 12, 13 or 14 digits, with the check
// digit right. Only the length and the check digit are read; the GS1 prefix and item reference are not.
package gtin

import (
	"strconv"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info holds the parts of a valid GTIN (R5).
type Info struct {
	Type       string `json:"type"`
	Value      string `json:"value"`
	CheckDigit string `json:"checkDigit"`
}

// Only the space is a separator (C-NORM-3). Eight, twelve, thirteen or fourteen digits remain (R1).
var shape = &norm.Shape{
	Separators: " ", Alphabet: check.Decimal, Lengths: []int{8, 12, 13, 14}, Rule: "gtin.R1",
}

// checkDigit is the check digit of the data digits d: weights 3 and 1 counting from the right, so the digit next to
// the check digit has weight 3, then (10 - S mod 10) mod 10, so a zero sum gives 0 (R2, R3).
func checkDigit(d string) int {
	sum := 0
	for i := range len(d) {
		w := 1
		if (len(d)-i)%2 == 1 {
			w = 3
		}
		sum += check.Value(d[i]) * w
	}
	return (10 - sum%10) % 10
}

// checkOK holds when the last digit of c is the check digit of the others.
func checkOK(c string) bool {
	last := len(c) - 1
	return checkDigit(c[:last]) == check.Value(c[last])
}

// IsValid reports whether v is a GTIN with a length of 8, 12, 13 or 14 and the right check digit. A bad value gives
// false.
func IsValid(v string) bool {
	c, ok := norm.Canonical(v, shape)
	return ok && checkOK(c)
}

// GetInfo returns the type, canonical value and check digit of a valid GTIN. A wrong length is invalid_input
// (gtin.R1); a right length with a wrong check digit is invalid_check_digit (gtin.R3).
func GetInfo(v string) (Info, error) {
	c, err := norm.Require("gtin.getInfo", v, shape)
	if err != nil {
		return Info{}, err
	}
	if !checkOK(c) {
		msg := "wrong check digit"
		return Info{}, norm.Fail(brasilinterface.KindInvalidCheckDigit, "gtin.getInfo", "", "gtin.R3", msg)
	}
	return Info{Type: "GTIN-" + strconv.Itoa(len(c)), Value: c, CheckDigit: c[len(c)-1:]}, nil
}
