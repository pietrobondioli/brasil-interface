// Package nbs checks, formats, parses and looks up the NBS codes of the 915 rows of the national services table. A
// code is nine digits, the first of them 1, written N.NNNN.NN.NN; the dots and the spaces at the ends are optional.
package nbs

import (
	"slices"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const (
	mask = "d.dddd.dd.dd"
	rule = "nbs.R4"
)

// shape is the normalisation of R1 and R4: nine digits. Every shape error is nbs.R4.
var shape = &norm.Shape{
	Rule: rule, OtherRule: rule, LetterRule: rule,
	Separators: ". ", Alphabet: check.Decimal, Lengths: []int{9},
}

// Info is the record of an NBS code (nbs.R3): the nine-digit code and the title printed on its row.
type Info struct {
	Code  string `json:"code"`
	Title string `json:"title"`
}

// IsValid reports whether v is one of the 915 codes of the table (nbs.R2). A malformed value is false.
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// Get returns the record of a code, false when v is not one of the 915 codes (C-NULL-1). A malformed key is simply
// not found, so Get never fails.
func Get(v string) (Info, bool) {
	c, ok := key(v)
	if !ok {
		return Info{}, false
	}
	i := slices.IndexFunc(codes, func(r codesRow) bool { return r.code == c })
	if i < 0 {
		return Info{}, false
	}
	return Info{Code: codes[i].code, Title: codes[i].title}, true
}

// Format returns the code as N.NNNN.NN.NN (nbs.R4). A value of the wrong shape is invalid_input.
func Format(v string) (string, error) {
	c, err := canonical("nbs.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the nine-digit canonical form (nbs.R4). It does not check the table. A value of the wrong shape is
// invalid_input.
func Parse(v string) (string, error) {
	return canonical("nbs.parse", v)
}

// key is the nine-digit form of v, false when v is not nine digits or its first digit is not 1 (nbs.R1).
func key(v string) (string, bool) {
	c, ok := norm.Canonical(v, shape)
	return c, ok && strings.HasPrefix(c, "1")
}

// canonical is the nine-digit form of v. A value of the wrong shape is invalid_input for fn, with nbs.R4.
func canonical(fn, v string) (string, error) {
	c, ok := key(v)
	if !ok {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule, "value has the wrong shape")
	}
	return c, nil
}
