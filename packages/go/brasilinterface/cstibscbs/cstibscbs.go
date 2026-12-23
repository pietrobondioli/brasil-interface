// Package cstibscbs checks and looks up the CST IBS/CBS codes of the 18 rows of the SVRS page. A code is three
// digits; the spaces are optional.
package cstibscbs

import (
	"slices"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const rule1 = "cstIbsCbs.R1"

// shape is the normalisation of R1. Only the space is a separator (C-NORM-3); any other character is invalid.
var shape = &norm.Shape{
	Rule: rule1, SymbolRule: rule1, AlphabetRule: rule1,
	Separators: " ", Alphabet: check.Decimal, Lengths: []int{3},
}

// Info is the record of a CST IBS/CBS code (cstIbsCbs.R3): the code, the description on the page and the validity
// (DEC-245). ValidUntil is nil while the code is in force.
type Info struct {
	Code        string  `json:"code"`
	Description string  `json:"description"`
	ValidFrom   string  `json:"validFrom"`
	ValidUntil  *string `json:"validUntil"`
}

// IsValid reports whether v is one of the 18 codes of the table (cstIbsCbs.R2). A malformed value is false.
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// Get returns the record of a code, false when v is not one of the 18 codes (C-NULL-1). Get never fails.
func Get(v string) (Info, bool) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return Info{}, false
	}
	i := slices.IndexFunc(cstIbsCbs, func(r cstIbsCbsRow) bool { return r.code == c })
	if i < 0 {
		return Info{}, false
	}
	r := cstIbsCbs[i]
	return Info{
		Code: r.code, Description: r.description, ValidFrom: r.validFrom, ValidUntil: norm.Optional(r.validUntil),
	}, true
}
