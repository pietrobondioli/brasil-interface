// Package cid10 checks CID-10 codes (cid10.R1 to R6): a letter, two digits and an optional subdivision digit, that
// appear in the official list. The list is generated from the source (cid10.R6).
package cid10

import (
	"regexp"
	"strings"
	"unicode"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info is one code of the list. A flag is nil when the source leaves it empty.
type Info struct {
	Code        string  `json:"code"`
	Description string  `json:"description"`
	Classif     *string `json:"classif"`
	RestrSexo   *string `json:"restrSexo"`
	CausaObito  *string `json:"causaObito"`
}

var shape = &norm.Shape{
	Separators: ". ", Upper: true, Alphabet: check.AlnumUpper, Lengths: []int{3, 4}, Rule: "cid10.R1",
}

var pattern = regexp.MustCompile(`^[A-Z]\d{2}\d?$`)

// hasSymbol reports whether v has a character that is neither a letter nor a digit, once the separators are gone.
// A value over the cap has none, so it breaks cid10.R1 (C-NORM-8).
func hasSymbol(v string) bool {
	s, ok := norm.Bounded(v)
	if !ok {
		return false
	}
	for _, r := range s {
		if !strings.ContainsRune(". ", r) && !unicode.IsLetter(r) && !unicode.IsNumber(r) {
			return true
		}
	}
	return false
}

// canonical is the canonical form of v, or invalid_input naming cid10.R2 for a symbol and cid10.R1 otherwise.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if ok && pattern.MatchString(c) {
		return c, nil
	}
	rule := shape.Rule
	if hasSymbol(v) {
		rule = "cid10.R2"
	}
	return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule, "value has the wrong shape")
}

// optional is s, or nil when s is empty (an absent cell).
func optional(s string) *string {
	if s == "" {
		return nil
	}
	return &s
}

// Get returns the record of a code in the list. The bool is false when the code is absent or malformed (C-NULL-1).
func Get(v string) (Info, bool) {
	c, err := canonical("cid10.get", v)
	if err != nil {
		return Info{}, false
	}
	for _, r := range cid10 {
		if r.code == c {
			return Info{
				Code:        r.code,
				Description: r.description,
				Classif:     optional(r.classif),
				RestrSexo:   optional(r.restrSexo),
				CausaObito:  optional(r.causaObito),
			}, true
		}
	}
	return Info{}, false
}

// IsValid reports whether v is a code of the CID-10 list (cid10.R1 to R3). A bad value gives false.
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// Format returns AAA.D for 4 characters and AAA for 3. It checks the shape, not the list (cid10.R4).
func Format(v string) (string, error) {
	c, err := canonical("cid10.format", v)
	if err != nil {
		return "", err
	}
	if len(c) == 4 {
		return c[:3] + "." + c[3:], nil
	}
	return c, nil
}

// Parse returns the canonical form, AAA or AAAD, with no dot. It checks the shape, not the list.
func Parse(v string) (string, error) {
	return canonical("cid10.parse", v)
}
