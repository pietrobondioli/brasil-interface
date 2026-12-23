// Package ncm formats, parses and checks the NCM item codes: eight digits written NNNN.NN.NN, 10,516 items in the
// Siscomex file. The dot and the spaces are optional.
package ncm

import (
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "dddd.dd.dd"

const rule1 = "ncm.R1"

// shape is the normalisation of R1. Every value of the wrong shape breaks R1, a symbol included (C-NORM-3); a dot
// outside its printed places breaks R3 first (DEC-244).
var shape = &norm.Shape{
	Rule: rule1, SymbolRule: rule1, AlphabetRule: rule1,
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

// dotOutOfPlace reports whether a complete code (eight digits once the spaces and dots are removed) has a dot
// outside its printed places (ncm.R3, DEC-244). Another length is judged by its length (R1). Spaces do not count.
func dotOutOfPlace(v string) bool {
	text, ok := norm.Bounded(v)
	if !ok {
		return false
	}
	chars := []rune(strings.ReplaceAll(text, " ", ""))
	var dots []int
	for i, c := range chars {
		if c == '.' {
			dots = append(dots, i)
		}
	}
	_, complete := norm.Canonical(v, shape)
	printed := len(dots) == 2 && dots[0] == 4 && dots[1] == 7
	return complete && len(dots) > 0 && !printed
}

// IsValid reports whether v is one of the 10,516 items, after R1 and R3 (R2). A malformed value is false.
func IsValid(v string) bool {
	if dotOutOfPlace(v) {
		return false
	}
	c, ok := norm.Canonical(v, shape)
	return ok && items[c]
}

// Format returns the item as NNNN.NN.NN (ncm.R3). A value of the wrong shape is invalid_input; the table is not
// checked.
func Format(v string) (string, error) {
	c, err := require("ncm.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// require is norm.Require, with R3 for a dot outside its printed places (DEC-244).
func require(fn, v string) (string, error) {
	if dotOutOfPlace(v) {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "ncm.R3", "value has the wrong shape")
	}
	return norm.Require(fn, v, shape)
}

// Parse returns the eight digits (ncm.R3). A value of the wrong shape is invalid_input; the table is not checked.
func Parse(v string) (string, error) {
	return require("ncm.parse", v)
}
