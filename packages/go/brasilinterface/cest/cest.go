// Package cest formats and parses the CEST code, seven digits written SS.III.SS, and reads its items in force.
package cest

import (
	"slices"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const mask = "dd.ddd.dd"

// shape is the normalisation of R1 to R3. A letter or digit in the wrong place is R1; another symbol is R3.
var shape = &norm.Shape{
	Rule: "cest.R1", SymbolRule: "cest.R3", AlphabetRule: "cest.R1",
	Separators: ". ", Alphabet: check.Decimal, Lengths: []int{7},
}

// Item is one item in force of a CEST code (cest.R6). NCM holds the entries as printed (R9), empty when there are none.
type Item struct {
	Annex       string   `json:"annex"`
	Item        string   `json:"item"`
	NCM         []string `json:"ncm"`
	Description string   `json:"description"`
}

// Info is the record of a CEST code (cest.R6): the code, the segment name and the items in force, in annex order.
type Info struct {
	Cest    string `json:"cest"`
	Segment string `json:"segment"`
	Items   []Item `json:"items"`
}

// IsValid reports whether the value is an item in force in the table of 22/12/2026 (R1 to R5).
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// rowsByCode holds the rows of each code, built once: the table is already in annex and item order (cest_data.py).
var rowsByCode = func() map[string][]cestRow {
	m := map[string][]cestRow{}
	for _, r := range cest {
		code := strings.ReplaceAll(r.cest, ".", "")
		m[code] = append(m[code], r)
	}
	return m
}()

// Get returns the record of a code, and false when it is not an item in force (R4, R5, C-NULL-1). It never fails.
func Get(v string) (Info, bool) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return Info{}, false
	}
	i := slices.IndexFunc(segments, func(s segmentsRow) bool { return s.codigo == c[:2] })
	rows, found := rowsByCode[c]
	if i < 0 || !found {
		return Info{}, false
	}
	items := make([]Item, 0, len(rows))
	for _, r := range rows {
		ncm := append([]string{}, r.ncm...)
		items = append(items, Item{Annex: r.anexo, Item: r.item, NCM: ncm, Description: r.descricao})
	}
	return Info{Cest: c, Segment: segments[i].nome, Items: items}, true
}

// Format returns the code as SS.III.SS (cest.R7). A value of the wrong shape is invalid_input.
func Format(v string) (string, error) {
	c, err := canonical("cest.format", v)
	if err != nil {
		return "", err
	}
	return check.Mask(mask, c), nil
}

// Parse returns the 7-digit canonical form (cest.R8). A value of the wrong shape is invalid_input.
func Parse(v string) (string, error) {
	return canonical("cest.parse", v)
}

// canonical is the 7-digit form of v. A value of the wrong shape is invalid_input for fn, with the rule it breaks.
func canonical(fn, v string) (string, error) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, fn, "", norm.Reason(v, shape), "value has the wrong shape",
		)
	}
	return c, nil
}
