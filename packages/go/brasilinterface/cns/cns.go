// Package cns checks the Brazilian health card number (CNS, cns.R1 to R7): 15 digits, definitive (first digit 1 or 2)
// or provisional (7, 8 or 9), with the check right for its type (DEC-104).
package cns

import (
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

var shape = &norm.Shape{
	Separators: " ", Alphabet: check.Decimal, Lengths: []int{15},
	Rule: "cns.R1", SymbolRule: "cns.R2", AlphabetRule: "cns.R2",
}

// weights are 15 down to 1: the weight of digit p (1-based) is 16 - p (R4, R7).
var weights = []int{15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1}

// canonical is the canonical digits of v, or invalid_input naming the rule it breaks (R1 length, R2 characters).
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		rule := norm.Reason(v, shape)
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule, "value has the wrong shape")
	}
	return c, nil
}

// definitiveOK checks a definitive number: the check digit, or the R5 case where the remainder is 1 (R4 to R6).
func definitiveOK(c string) bool {
	total := check.WeightedSum(c, weights[:11])
	if total%11 == 1 {
		return c[11:14] == "001" && int(c[14]-'0') == 11-(total+2)%11
	}
	return c[11:14] == "000" && int(c[14]-'0') == check.Mod11(total)
}

// checksOK is the check of R3 to R7: the first digit names the type, and each type has its own sum.
func checksOK(c string) bool {
	switch c[0] {
	case '1', '2':
		return definitiveOK(c)
	case '7', '8', '9':
		return check.WeightedSum(c, weights)%11 == 0
	}
	return false
}

// IsValid reports whether v is a CNS with the right shape and check digits. A bad value gives false.
func IsValid(v string) bool {
	c, err := canonical("cns.isValid", v)
	return err == nil && checksOK(c)
}

// Format returns the 15 canonical digits, with no mask (DEC-105). It does not check the check digits.
func Format(v string) (string, error) {
	return canonical("cns.format", v)
}

// Parse returns the 15-digit canonical form. It does not check the check digits.
func Parse(v string) (string, error) {
	return canonical("cns.parse", v)
}
