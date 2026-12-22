// Package cest formats and parses the CEST code, seven digits written SS.III.SS. The segment list and the items in
// force are not checked (C-SIG-2), because no item table is built yet.
package cest

import (
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "dd.ddd.dd"

// shape is the normalisation of R1 to R3. A letter or digit in the wrong place is R1; another symbol is R3.
var shape = &norm.Shape{
	Rule: "cest.R1", OtherRule: "cest.R3", LetterRule: "cest.R1",
	Separators: ". ", Alphabet: check.Decimal, Lengths: []int{7},
}

// Format returns the code as SS.III.SS (cest.R7). A value of the wrong shape is invalid_input.
func Format(v string) (string, error) {
	c, err := canonical("cest.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the 7-digit canonical form (cest.R8). A value of the wrong shape is invalid_input.
func Parse(v string) (string, error) {
	return canonical("cest.parse", v)
}

// canonical is the 7-digit form of v. A value of the wrong shape is invalid_input for fn, with the rule it breaks.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	return c, nil
}
