// Package serviceitem checks and looks up the service list subitems, written N.NN, of the 200 rows with a wording. An
// item is 1 to 40 with no leading zero; the dot is part of the code, and the spaces at the ends or inside are optional.
package serviceitem

import (
	"slices"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// shape is the normalisation of R1: the space is removed and any length is kept. The table lookup then needs an exact
// code of the table, so no pattern check is needed.
const rule = "serviceItem.R1"

var shape = &norm.Shape{
	Rule: rule, SymbolRule: rule, AlphabetRule: rule,
	Separators: " ", Alphabet: check.Decimal + ".", AnyLength: true,
}

// Info is the record of a subitem (serviceItem.R3): the code in the N.NN form and the wording in force.
type Info struct {
	Code        string `json:"code"`
	Description string `json:"description"`
}

// IsValid reports whether v is one of the 200 subitems with a wording (serviceItem.R2). A malformed value is false.
func IsValid(v string) bool {
	_, ok := Get(v)
	return ok
}

// Get returns the record of a subitem, false when v is not one of the 200 (C-NULL-1). A malformed key is simply not
// found, so Get never fails.
func Get(v string) (Info, bool) {
	c, ok := norm.Canonical(v, shape)
	if !ok {
		return Info{}, false
	}
	i := slices.IndexFunc(subitems, func(r subitemsRow) bool { return r.code == c })
	if i < 0 {
		return Info{}, false
	}
	return Info{Code: subitems[i].code, Description: subitems[i].description}, true
}
