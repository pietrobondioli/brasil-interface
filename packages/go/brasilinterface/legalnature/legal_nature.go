// Package legalnature checks, formats, parses and looks up the legal nature codes of the TNJ 2021: 92 codes of four
// digits, printed NNN-D, in five categories. The hyphen and the spaces are optional.
package legalnature

import (
	"crypto/rand"
	"io"
	"math/big"
	"slices"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const (
	mask   = "ddd-d"
	ruleR8 = "legalNature.R8"
)

// shape is the normalisation of R6 and R8. Every shape failure, a value over the cap included, is R8
// (DEC-223, DEC-225).
var shape = &norm.Shape{
	Rule: ruleR8, SymbolRule: ruleR8, AlphabetRule: ruleR8,
	Separators: "- ", Alphabet: check.Decimal, Lengths: []int{4},
}

// Info is the record of a code (legalNature.R9, R10): the 4-digit code, the name as printed and the category.
type Info struct {
	Code        string `json:"code"`
	Description string `json:"description"`
	Category    string `json:"category"`
}

func toInfo(r legalNatureRow) Info {
	return Info{Code: r.code, Description: r.description, Category: r.category}
}

// IsValid reports whether v is one of the 92 codes of the table, after R6 and R8 (R3, R9). A malformed value is false.
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// Get returns the record of a code, false when v is not one of the 92 codes (R4, C-NULL-1). Get never fails.
func Get(v string) (Info, bool) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return Info{}, false
	}
	i := slices.IndexFunc(legalNature, func(r legalNatureRow) bool { return r.code == c })
	if i < 0 {
		return Info{}, false
	}
	return toInfo(legalNature[i]), true
}

// GetDescription returns the name of a code, false when v is not one of the 92 codes (R4, C-NULL-1).
func GetDescription(v string) (string, bool) {
	r, ok := Get(v)
	return r.Description, ok
}

// Format returns the code as NNN-D (R12). It does not check the table (C-SIG-2). A value of the wrong shape
// is invalid_input.
func Format(v string) (string, error) {
	c, err := canonical("legalNature.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the 4-digit canonical form (R12). It does not check the table (C-SIG-2). A value of the wrong shape
// is invalid_input.
func Parse(v string) (string, error) {
	return canonical("legalNature.parse", v)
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

// Generate returns one of the 92 codes in the canonical form (R13). Test data only: never use it as a real code.
func Generate() string {
	return generateWith(rand.Reader)
}

// generateWith is Generate with the random source injected, so a test can make the source fail.
func generateWith(r io.Reader) string {
	i, err := rand.Int(r, big.NewInt(int64(len(legalNature))))
	if err != nil {
		panic(err)
	}
	return legalNature[i.Int64()].code
}

// List returns the 92 codes, in ascending code order (R5, R14).
func List() []Info {
	out := make([]Info, 0, len(legalNature))
	for _, r := range legalNature {
		out = append(out, toInfo(r))
	}
	return out
}

// ListByCategory returns the codes of one category, the first digit, in code order (R10, R14). The category is
// trimmed (R6). Anything that is not 1 to 5 is invalid_argument with field category.
func ListByCategory(category string) ([]Info, error) {
	c := norm.Trim(category)
	if _, ok := categories[c]; !ok {
		return nil, norm.Fail(
			brasilinterface.KindInvalidArgument, "legalNature.listByCategory", "category", "legalNature.R10",
			"category must be 1, 2, 3, 4 or 5",
		)
	}
	out := []Info{}
	for _, r := range legalNature {
		if r.category == c {
			out = append(out, toInfo(r))
		}
	}
	return out, nil
}
