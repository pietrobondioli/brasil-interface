// Package cst checks the ICMS CST: an origin digit from Table A (0 to 8) followed by a taxation code from Table B.
package cst

import (
	"slices"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// taxation is the 15 Table B codes in force (cst.R4).
var taxation = []string{"00", "02", "10", "15", "20", "30", "40", "41", "50", "51", "53", "60", "61", "70", "90"}

// IsValid reports whether v is an origin from 0 to 8 with a Table B code in force (cst.R5). It never fails; a value
// that is not three characters, or is over the cap, is false.
func IsValid(v string) bool {
	s, ok := norm.Bounded(v)
	s = strings.ReplaceAll(s, " ", "")
	return ok && len(s) == 3 && strings.IndexByte("012345678", s[0]) >= 0 && slices.Contains(taxation, s[1:])
}
