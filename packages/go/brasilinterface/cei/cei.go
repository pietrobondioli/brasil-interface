// Package cei validates, formats and parses the CEI, the registration of a construction work: 12 digits, shown as
// XX.XXX.XXXXX/XX. The check digit is checked (cei.R3). Format and Parse check the shape only.
package cei

import (
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "dd.ddd.ddddd/dd"

var shape = &norm.Shape{
	Rule: "cei.R1", SymbolRule: "cei.R2", AlphabetRule: "cei.R2",
	Separators: ". /-", Alphabet: check.Decimal, Lengths: []int{12},
}

var weights = []int{7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4}

// IsValid reports whether v is a CEI: 12 digits after normalisation, with the check digit right (cei.R1 to R3).
func IsValid(v string) bool {
	c, ok := norm.Canonical(v, shape)
	return ok && checkOK(c)
}

// Format returns XX.XXX.XXXXX/XX. It checks the shape only (cei.R4).
func Format(v string) (string, error) {
	c, err := canonical("cei.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the 12 digits. It checks the shape only (cei.R5).
func Parse(v string) (string, error) {
	return canonical("cei.parse", v)
}

// canonical is the 12 digits of v. A value of the wrong shape is invalid_input, with the rule it breaks.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	return c, nil
}

// checkOK reports whether the twelfth digit of c is the check digit of the first eleven (cei.R3).
func checkOK(c string) bool {
	s := check.WeightedSum(c, weights)
	t := (s/10)%10 + s%10
	return c[11] == check.Decimal[(10-t%10)%10]
}
