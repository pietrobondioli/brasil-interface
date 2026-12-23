// Package cbo checks CBO 2002 occupation codes (cbo.R1 to R3): six digits, or NNNN-NN, that appear in the MTE list.
// The list is generated from the source (cbo.R3).
package cbo

import (
	"strings"
	"unicode"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info is one occupation of the list, as Get returns it.
type Info struct {
	Code  string `json:"code"`
	Title string `json:"title"`
}

const (
	ruleR1 = "cbo.R1"
	ruleR2 = "cbo.R2"
	// hyphenAt is the index of the hyphen in the printed form NNNN-NN (cbo.R2, DEC-122).
	hyphenAt = 4
)

// digits returns the six digits of v, or "" and the rule it breaks. The cap and the type give cbo.R1 first
// (C-NORM-8). A symbol is cbo.R2: the hyphen counts only at index 4. The ASCII space is a separator anywhere
// (C-NORM-3). A letter, a digit outside ASCII or a wrong length is cbo.R1.
func digits(v string) (d, rule string) {
	s, ok := norm.Bounded(v)
	if !ok {
		return "", ruleR1
	}
	d, ok = stripSymbols(s)
	if !ok {
		return "", ruleR2
	}
	if len(d) != 6 || !norm.Digits(d) {
		return "", ruleR1
	}
	return d, ""
}

// stripSymbols drops the ASCII spaces and the hyphen at hyphenAt. It returns false when another symbol is left.
func stripSymbols(s string) (string, bool) {
	var out []rune
	for i, r := range []rune(strings.ReplaceAll(s, " ", "")) {
		switch {
		case r == '-' && i == hyphenAt:
		case r == '-' || !unicode.IsLetter(r) && !unicode.IsNumber(r):
			return "", false
		default:
			out = append(out, r)
		}
	}
	return string(out), true
}

// canonical is the six digits of v, or invalid_input naming the function and the rule v breaks.
func canonical(fn, v string) (string, error) {
	d, rule := digits(v)
	if rule != "" {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule, "value has the wrong shape")
	}
	return d, nil
}

// Get returns the record of a code in the list. The bool is false when the code is absent or malformed (C-NULL-1).
func Get(v string) (Info, bool) {
	d, rule := digits(v)
	if rule != "" {
		return Info{}, false
	}
	for _, r := range cbo {
		if r.code == d {
			return Info{Code: r.code, Title: r.title}, true
		}
	}
	return Info{}, false
}

// IsValid reports whether v is one of the 2,694 codes of the CBO 2002 list (cbo.R1 to R3). A bad value gives false.
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// Format returns the printed form NNNN-NN. It checks the shape, not the list (cbo.R4).
func Format(v string) (string, error) {
	d, err := canonical("cbo.format", v)
	if err != nil {
		return "", err
	}
	return d[:hyphenAt] + "-" + d[hyphenAt:], nil
}

// Parse returns the six digits, with no hyphen. It checks the shape, not the list.
func Parse(v string) (string, error) {
	return canonical("cbo.parse", v)
}
