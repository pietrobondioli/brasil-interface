// Package caepf validates, formats and parses the CAEPF, the registration of a rural producer: 14 digits, shown as
// XXX.XXX.XXX/XXX-XX. The two check digits are checked (caepf.R4 to R6). Format and Parse check the shape only.
package caepf

import (
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "ddd.ddd.ddd/ddd-dd"

var shape = &norm.Shape{
	Rule: "caepf.R1", SymbolRule: "caepf.R2", AlphabetRule: "caepf.R2",
	Separators: ". /-", Alphabet: check.Decimal, Lengths: []int{14},
}

var (
	w1 = []int{6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9}
	w2 = []int{5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9}
)

// IsValid reports whether v is a CAEPF: 14 digits after normalisation, with both check digits right (caepf.R1 to R6).
func IsValid(v string) bool {
	c, ok := norm.Canonical(v, shape)
	return ok && checkOK(c)
}

// Format returns XXX.XXX.XXX/XXX-XX. It checks the shape only (caepf.R7).
func Format(v string) (string, error) {
	c, err := canonical("caepf.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the 14 digits. It checks the shape only (caepf.R8).
func Parse(v string) (string, error) {
	return canonical("caepf.parse", v)
}

// canonical is the 14 digits of v. A value of the wrong shape is invalid_input, with the rule it breaks.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	return c, nil
}

// checkOK reports whether the check digits of the 14 digits c are right: dv1 and dv2 over the first 12, then the
// two digits of (dv1 × 10 + dv2 + 12) mod 100 (caepf.R4 to R6).
func checkOK(c string) bool {
	dv1 := mod11(check.WeightedSum(c, w1))
	dv2 := mod11(check.WeightedSum(c, w2[:12]) + dv1*w2[12])
	want := (dv1*10 + dv2 + 12) % 100
	return c[12] == check.Decimal[want/10] && c[13] == check.Decimal[want%10]
}

// mod11 is the remainder mod 11, with 10 read as 0.
func mod11(sum int) int {
	if r := sum % 11; r != 10 {
		return r
	}
	return 0
}
