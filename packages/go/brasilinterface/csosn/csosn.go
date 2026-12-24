// Package csosn checks the CSOSN of the Simples Nacional: one of the 10 codes of Annex III-A.
package csosn

import (
	"slices"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// codes are the 10 codes of Annex III-A (csosn.R3).
var codes = []string{"101", "102", "103", "201", "202", "203", "300", "400", "500", "900"}

// IsValid reports whether v is one of the 10 CSOSN codes of Annex III-A (csosn.R5). It never fails; a value that is
// not one of the codes, or is over the cap, is false.
func IsValid(v string) bool {
	s, ok := norm.Bounded(v)
	return ok && slices.Contains(codes, strings.ReplaceAll(s, " ", ""))
}
