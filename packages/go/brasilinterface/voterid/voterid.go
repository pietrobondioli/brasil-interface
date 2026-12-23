// Package voterid validates Brazilian voter ID numbers (12 digits: 8 sequence, 2 UF code, 2 check digits).
// Generate returns test data only: it can belong to a real voter.
package voterid

import (
	"crypto/rand"
	"io"
	"strconv"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

var shape = &norm.Shape{
	Rule: "voterId.R1", SymbolRule: "voterId.R2", AlphabetRule: "voterId.R2",
	Separators: " ", Alphabet: check.Decimal, Lengths: []int{12},
}

var (
	w1 = []int{2, 3, 4, 5, 6, 7, 8, 9}
	w2 = []int{7, 8, 9}
)

// Mode selects the rule for SP and MG remainder 0 (voterId.R7). The zero value is the default, permissive.
type Mode struct{ name string }

// The modes. ModePermissive accepts check digit 0 or 1 for SP and MG; ModeStrict accepts 1 only.
var (
	ModePermissive = Mode{"permissive"}
	ModeStrict     = Mode{"strict"}
)

// IsValidOption configures IsValid.
type IsValidOption func(*isValidOptions)

type isValidOptions struct {
	mode Mode
}

// WithMode sets the mode. The default is ModePermissive.
func WithMode(m Mode) IsValidOption {
	return func(o *isValidOptions) { o.mode = m }
}

// IsValid reports whether v is a valid voter ID (voterId.R1 to voterId.R8).
func IsValid(v string, opts ...IsValidOption) bool {
	o := norm.Options(opts)
	s, ok := norm.Canonical(v, shape)
	return ok && ufOK(ufCode(s)) && wrongDigitRule(s, o.mode) == ""
}

// Info is the result of GetInfo.
type Info struct {
	Uf string `json:"uf"`
}

// GetInfo returns the UF of issue of a valid voter ID (voterId.R10). It checks the value in permissive
// mode (voterId.R11).
func GetInfo(v string) (Info, error) {
	s, err := norm.Require("voterId.getInfo", v, shape)
	if err != nil {
		return Info{}, err
	}
	if !ufOK(ufCode(s)) {
		return Info{}, norm.Fail(
			brasilinterface.KindInvalidInput, "voterId.getInfo", "", "voterId.R4", "UF code outside 01-28",
		)
	}
	if rule := wrongDigitRule(s, ModePermissive); rule != "" {
		return Info{}, norm.Fail(
			brasilinterface.KindInvalidCheckDigit, "voterId.getInfo", "", rule, "check digits do not match",
		)
	}
	return Info{Uf: ufCodes[s[8:10]]}, nil
}

// Parse returns the 12-digit canonical form. It checks the shape only (voterId.R12).
func Parse(v string) (string, error) {
	return norm.Require("voterId.parse", v, shape)
}

// Generate returns a random voter ID that is valid in strict mode, with a UF code from 01 to 28. Test data only.
func Generate() string {
	return generateWith(rand.Reader)
}

// generateWith is Generate with the random source injected, so a test can script the draws.
func generateWith(r io.Reader) string {
	base := check.Chars(r, 8, check.Decimal)
	head := base + check.Chars(r, 2, check.Decimal)
	for !ufOK(ufCode(head)) {
		head = base + check.Chars(r, 2, check.Decimal)
	}
	uf := ufCode(head)
	dv1 := strictDigit(check.WeightedSum(head, w1), uf)
	dv2 := strictDigit(check.WeightedSum(head[8:]+strconv.Itoa(dv1), w2), uf)
	return head + strconv.Itoa(dv1) + strconv.Itoa(dv2)
}

// ufCode is the UF code at positions 9-10 as a number (voterId.R3).
func ufCode(s string) int {
	return check.Value(s[8])*10 + check.Value(s[9])
}

// ufOK reports whether the UF code is in the UF table, 01 to 28 (voterId.R4).
func ufOK(code int) bool {
	return code >= 1 && code <= len(ufCodes)
}

func isSPorMG(uf int) bool {
	return uf == 1 || uf == 2
}

// strictDigit is the one check digit ModeStrict accepts for a sum (voterId.R7).
func strictDigit(sum, uf int) int {
	r := sum % 11
	switch {
	case r == 10:
		return 0
	case r == 0 && isSPorMG(uf):
		return 1
	default:
		return r
	}
}

// accepts reports whether digit d is accepted for a sum in the mode (voterId.R7). It reads the name of the mode, not
// ModeStrict, which a program can assign to.
func accepts(sum, uf int, m Mode, d int) bool {
	if m.name != "strict" && sum%11 == 0 && isSPorMG(uf) {
		return d == 0 || d == 1
	}
	return d == strictDigit(sum, uf)
}

// wrongDigitRule is the rule of the first wrong check digit: voterId.R5 for DV1 (position 11), voterId.R6 for DV2
// (position 12). DV2 uses DV1 as written. It is "" when both are accepted.
func wrongDigitRule(s string, m Mode) string {
	uf := ufCode(s)
	if !accepts(check.WeightedSum(s, w1), uf, m, check.Value(s[10])) {
		return "voterId.R5"
	}
	if !accepts(check.WeightedSum(s[8:], w2), uf, m, check.Value(s[11])) {
		return "voterId.R6"
	}
	return ""
}
