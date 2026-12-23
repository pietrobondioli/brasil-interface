// Package cfop checks, formats, parses and looks up the CFOP codes of the 619 rows of the tax table. A code is four
// digits, written X.XXX; the dot and the spaces at the ends are optional.
package cfop

import (
	"slices"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "d.ddd"

// shape is the normalisation of R1 and R2. A letter or digit in the wrong place is R1; another symbol is R2.
var shape = &norm.Shape{
	Rule: "cfop.R1", SymbolRule: "cfop.R2", AlphabetRule: "cfop.R1",
	Separators: ". ", Alphabet: check.Decimal, Lengths: []int{4},
}

// Info is the record of a CFOP code (cfop.R4): the code as X.XXX, the wording in force (R5), the direction and the
// destination.
type Info struct {
	Code        string `json:"code"`
	Description string `json:"description"`
	Direction   string `json:"direction"`
	Destination string `json:"destination"`
}

// IsValid reports whether v is one of the 619 codes of the table (cfop.R3). A malformed value is false.
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// Get returns the record of a code, false when v is not one of the 619 codes (C-NULL-1). A malformed key is simply
// not found, so Get never fails.
func Get(v string) (Info, bool) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return Info{}, false
	}
	i := slices.IndexFunc(cfop, func(r cfopRow) bool { return strings.ReplaceAll(r.code, ".", "") == c })
	if i < 0 {
		return Info{}, false
	}
	r := cfop[i]
	return Info{Code: r.code, Description: r.description, Direction: r.direction, Destination: r.destination}, true
}

// Format returns the code as X.XXX (cfop.R6). A value of the wrong shape is invalid_input.
func Format(v string) (string, error) {
	c, err := canonical("cfop.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the 4-digit canonical form (cfop.R7). It does not check the table. A value of the wrong shape is
// invalid_input.
func Parse(v string) (string, error) {
	return canonical("cfop.parse", v)
}

// canonical is the 4-digit form of v. A value of the wrong shape is invalid_input for fn, with the rule it breaks.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	return c, nil
}
