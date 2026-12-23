// Package cnae checks, formats, parses and looks up the CNAE subclass codes of CNAE-Subclasses 2.3: 1,332 codes of
// seven digits, written NNNN-N/NN. Spaces are optional at any place.
package cnae

import (
	"slices"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const (
	mask   = "dddd-d/dd"
	ruleR1 = "cnae.R1"
	ruleR3 = "cnae.R3"
)

// symbols are the ASCII symbols that are not the hyphen and the slash (R6, step 1).
const symbols = "!\"#$%&'()*+,.:;<=>?@[\\]^_`{|}~"

// Info is the record of a subclass (cnae.R4): the seven-digit code and the description as the API serves it.
type Info struct {
	Code        string `json:"code"`
	Description string `json:"description"`
}

// digits returns the seven digits of v when it satisfies R1 and R3, and false otherwise (C-NORM-2, C-NORM-3, C-NORM-8).
func digits(v string) (string, bool) {
	t, ok := norm.Bounded(v)
	if !ok {
		return "", false
	}
	s := strings.ReplaceAll(t, " ", "")
	if len(s) == 7 && isDigits(s) {
		return s, true
	}
	if len(s) == 9 && s[4] == '-' && s[6] == '/' && isDigits(s[:4]+s[5:6]+s[7:]) {
		return s[:4] + s[5:6] + s[7:], true
	}
	return "", false
}

// rule is the rule a wrong value breaks, in the order of R6 (DEC-211): a symbol, then a non-digit, then the mask.
func rule(v string) string {
	t, ok := norm.Bounded(v)
	if !ok {
		return ruleR1
	}
	s := strings.ReplaceAll(t, " ", "")
	if strings.ContainsFunc(s, func(r rune) bool { return strings.ContainsRune(symbols, r) }) {
		return ruleR3
	}
	if strings.ContainsFunc(s, func(r rune) bool { return !strings.ContainsRune("0123456789-/", r) }) {
		return ruleR1
	}
	if strings.ContainsAny(s, "-/") {
		return ruleR3
	}
	return ruleR1
}

func isDigits(s string) bool {
	for i := range len(s) {
		if s[i] < '0' || s[i] > '9' {
			return false
		}
	}
	return true
}

// canonical is the seven digits of v. A value of the wrong shape is invalid_input for fn, with the rule it breaks.
func canonical(fn, v string) (string, error) {
	s, ok := digits(v)
	if !ok {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule(v), "value has the wrong shape")
	}
	return s, nil
}

// IsValid reports whether v is one of the 1,332 subclass codes of the list (cnae.R2). A malformed value is false.
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// Get returns the record of a subclass, false when the code is not in the list (C-NULL-1). Get never fails.
func Get(v string) (Info, bool) {
	s, ok := digits(v)
	if !ok {
		return Info{}, false
	}
	i := slices.IndexFunc(cnae, func(r cnaeRow) bool { return r.code == s })
	if i < 0 {
		return Info{}, false
	}
	r := cnae[i]
	return Info{Code: r.code, Description: r.description}, true
}

// Format returns the code as NNNN-N/NN (cnae.R5). It does not check the list. A value of the wrong shape is
// invalid_input.
func Format(v string) (string, error) {
	c, err := canonical("cnae.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the seven digits (cnae.R3). It does not check the list. A value of the wrong shape is invalid_input.
func Parse(v string) (string, error) {
	return canonical("cnae.parse", v)
}
