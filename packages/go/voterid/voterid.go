// Package voterid validates Brazilian voter ID numbers (12 digits: 8 sequence, 2 UF code, 2 check digits).
// Generate returns test data only: it can belong to a real voter.
package voterid

import (
	"strconv"

	brasilinterface "github.com/pietrobondioli/brasil-interface/packages/go"
	"github.com/pietrobondioli/brasil-interface/packages/go/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/internal/norm"
)

var shape = norm.Shape{Separators: " ", Alphabet: check.Decimal, Lengths: []int{12}}

var (
	w1 = []int{2, 3, 4, 5, 6, 7, 8, 9}
	w2 = []int{7, 8, 9}
)

// Mode selects the rule for SP and MG remainder 0 (voterId.R7). The zero value is ModePermissive.
type Mode uint8

// The modes. ModePermissive accepts check digit 0 or 1 for SP and MG; ModeStrict accepts 1 only.
const (
	ModePermissive Mode = iota
	ModeStrict
)

// IsValidOption configures IsValid.
type IsValidOption func(*isValidOptions)

type isValidOptions struct {
	mode Mode
}

// WithMode sets the mode. An unknown Mode value makes IsValid return invalid_argument.
func WithMode(m Mode) IsValidOption {
	return func(o *isValidOptions) { o.mode = m }
}

// IsValid reports whether v is a valid voter ID (voterId.R1 to voterId.R8). It returns invalid_argument
// for an unknown mode.
func IsValid(v string, opts ...IsValidOption) (bool, error) {
	var o isValidOptions
	for _, opt := range opts {
		opt(&o)
	}
	if o.mode != ModePermissive && o.mode != ModeStrict {
		return false, norm.Fail(brasilinterface.KindInvalidArgument, "voterId.isValid", "mode must be permissive or strict")
	}
	s, ok := norm.Canonical(v, shape)
	if !ok {
		return false, nil
	}
	return ufOK(ufCode(s)) && checkDigits(s, o.mode), nil
}

// Info is the result of GetInfo.
type Info struct {
	UF string `json:"uf"`
}

// GetInfo returns the UF of issue of a valid voter ID (voterId.R10). It checks the value in permissive
// mode (voterId.R11).
func GetInfo(v string) (Info, error) {
	s, err := norm.Require("voterId.getInfo", v, shape)
	if err != nil {
		return Info{}, err
	}
	if !ufOK(ufCode(s)) {
		return Info{}, norm.Fail(brasilinterface.KindInvalidInput, "voterId.getInfo", "UF code outside 01-28")
	}
	if !checkDigits(s, ModePermissive) {
		return Info{}, norm.Fail(brasilinterface.KindInvalidCheckDigit, "voterId.getInfo", "check digits do not match")
	}
	return Info{UF: ufCodes[s[8:10]]}, nil
}

// Parse returns the 12-digit canonical form. It checks the shape only (voterId.R12).
func Parse(v string) (string, error) {
	return norm.Require("voterId.parse", v, shape)
}

// Generate returns a random voter ID that is valid in strict mode, with a UF code from 01 to 28. Test data only.
func Generate() string {
	base := check.Chars(8, check.Decimal)
	head := base + check.Chars(2, check.Decimal)
	for !ufOK(ufCode(head)) {
		head = base + check.Chars(2, check.Decimal)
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

// accepts reports whether digit d is accepted for a sum in the mode (voterId.R7).
func accepts(sum, uf int, mode Mode, d int) bool {
	if mode == ModePermissive && sum%11 == 0 && isSPorMG(uf) {
		return d == 0 || d == 1
	}
	return d == strictDigit(sum, uf)
}

// checkDigits reports whether DV1 (position 11) and DV2 (position 12) are accepted (voterId.R5, voterId.R6).
// DV2 uses DV1 as written.
func checkDigits(s string, mode Mode) bool {
	uf := ufCode(s)
	sum1 := check.WeightedSum(s, w1)
	sum2 := check.WeightedSum(s[8:], w2)
	return accepts(sum1, uf, mode, check.Value(s[10])) && accepts(sum2, uf, mode, check.Value(s[11]))
}
