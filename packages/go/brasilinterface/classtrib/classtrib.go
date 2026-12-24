// Package classtrib checks and looks up the cClassTrib codes of the 173 rows of the SVRS page. A code is six digits;
// the spaces are optional. Its CST is the first three digits.
package classtrib

import (
	"slices"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const rule1 = "classTrib.R1"

// shape is the normalisation of R1. Only the space is a separator (C-NORM-3); any other character is invalid.
var shape = &norm.Shape{
	Rule: rule1, SymbolRule: rule1, AlphabetRule: rule1,
	Separators: " ", Alphabet: check.Decimal, Lengths: []int{6},
}

// Info is the record of a cClassTrib code (classTrib.R3): the code, the description on the page, the CST and the
// validity (DEC-245). ValidUntil is nil while the row is in force.
type Info struct {
	Code        string  `json:"code"`
	Description string  `json:"description"`
	CST         string  `json:"cst"`
	ValidFrom   string  `json:"validFrom"`
	ValidUntil  *string `json:"validUntil"`
}

// IsValid reports whether v is one of the 173 codes of the table (classTrib.R2). A malformed value is false.
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// Get returns the record of a code, false when v is not one of the 173 codes (C-NULL-1). Get never fails.
func Get(v string) (Info, bool) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return Info{}, false
	}
	i := slices.IndexFunc(classTrib, func(r classTribRow) bool { return r.code == c })
	if i < 0 {
		return Info{}, false
	}
	r := classTrib[i]
	return Info{
		Code: r.code, Description: r.description, CST: r.cst, ValidFrom: r.validFrom,
		ValidUntil: norm.Optional(r.validUntil),
	}, true
}
