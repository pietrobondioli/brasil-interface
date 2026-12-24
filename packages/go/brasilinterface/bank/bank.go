// Package bank finds the participants of the Brazilian payment system (STR) by clearing code or ISPB (bank.R1 to R8).
// The data is generated from the official list (bank.R8); a lookup with a malformed key finds nothing.
package bank

import (
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Info is one participant. Code is nil when the participant has no clearing code (DEC-110).
type Info struct {
	Ispb                string  `json:"ispb"`
	ShortName           string  `json:"shortName"`
	Code                *string `json:"code"`
	ParticipatesInCompe bool    `json:"participatesInCompe"`
	MainAccess          string  `json:"mainAccess"`
	FullName            string  `json:"fullName"`
	StartDate           string  `json:"startDate"`
}

var (
	codeShape = &norm.Shape{Separators: " ", Alphabet: check.Decimal, Lengths: []int{3}, Rule: "bank.R2"}
	ispbShape = &norm.Shape{Separators: " ", Alphabet: check.Decimal, Lengths: []int{8}, Rule: "bank.R2"}
)

// optional is s, or nil when s is empty (an absent cell).
func optional(s string) *string {
	if s == "" {
		return nil
	}
	return &s
}

// compeYes is the value of the clearing-house flag that means the participant takes part (bank.R8).
const compeYes = "Sim"

func toInfo(r *banksRow) Info {
	return Info{
		Ispb:                r.ispb,
		ShortName:           r.shortName,
		Code:                optional(r.code),
		ParticipatesInCompe: r.participatesInCompe == compeYes,
		MainAccess:          r.mainAccess,
		FullName:            r.fullName,
		StartDate:           r.startDate,
	}
}

// GetByCode returns the participant with this 3-digit clearing code. The bool is false when there is none, or the key
// is not 3 digits (C-NULL-1).
func GetByCode(code string) (Info, bool) {
	key, ok := norm.Canonical(code, codeShape)
	if !ok {
		return Info{}, false
	}
	for i := range banks {
		if banks[i].code == key {
			return toInfo(&banks[i]), true
		}
	}
	return Info{}, false
}

// GetByIspb returns the participant with this 8-digit ISPB. The bool is false when there is none, or the key is not
// 8 digits (C-NULL-1).
func GetByIspb(ispb string) (Info, bool) {
	key, ok := norm.Canonical(ispb, ispbShape)
	if !ok {
		return Info{}, false
	}
	for i := range banks {
		if banks[i].ispb == key {
			return toInfo(&banks[i]), true
		}
	}
	return Info{}, false
}

// List returns all 474 participants, in ascending ISPB order (bank.R7).
func List() []Info {
	out := make([]Info, 0, len(banks))
	for i := range banks {
		out = append(out, toInfo(&banks[i]))
	}
	return out
}
