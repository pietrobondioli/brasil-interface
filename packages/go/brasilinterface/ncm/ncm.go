// Package ncm formats, parses and checks the NCM item codes: eight digits written NNNN.NN.NN, 10,516 items in the
// Siscomex file. The dot and the spaces are optional.
package ncm

import (
	"strings"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "dddd.dd.dd"

const rule1 = "ncm.R1"

// shape is the normalisation of R1. Every value of the wrong shape breaks R1, a symbol included (DEC-242).
var shape = &norm.Shape{
	Rule: rule1, OtherRule: rule1, LetterRule: rule1,
	Separators: ". ", Alphabet: check.Decimal, Lengths: []int{8},
}

// items is the set of the 10,516 item codes, as eight digits.
var items = func() map[string]bool {
	m := make(map[string]bool, len(ncm))
	for _, r := range ncm {
		m[strings.ReplaceAll(r.code, ".", "")] = true
	}
	return m
}()

// IsValid reports whether v is one of the 10,516 items, after R1 (R2). A malformed value is false.
func IsValid(v string) bool {
	c, ok := norm.Canonical(v, shape)
	return ok && items[c]
}

// Format returns the item as NNNN.NN.NN (ncm.R3). A value of the wrong shape is invalid_input; the table is not
// checked.
func Format(v string) (string, error) {
	c, err := norm.Require("ncm.format", v, shape)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the eight digits (ncm.R3). A value of the wrong shape is invalid_input; the table is not checked.
func Parse(v string) (string, error) {
	return norm.Require("ncm.parse", v, shape)
}
