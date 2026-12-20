// Package cpf validates, formats and inspects CPF numbers, the Receita Federal number of a natural
// person (11 digits, 2 check digits). Generate returns test data only: it can belong to a real person.
package cpf

import (
	"slices"
	"strconv"

	brasilinterface "github.com/pietrobondioli/brasil-interface/packages/go"
	"github.com/pietrobondioli/brasil-interface/packages/go/internal/check"
	"github.com/pietrobondioli/brasil-interface/packages/go/internal/norm"
)

const mask = "ddd.ddd.ddd-dd"

var shape = norm.Shape{Separators: " .-", Alphabet: check.Decimal, Lengths: []int{11}}

var (
	w1 = []int{10, 9, 8, 7, 6, 5, 4, 3, 2}
	w2 = []int{11, 10, 9, 8, 7, 6, 5, 4, 3, 2}
)

// regions maps the 9th digit to its UFs (cpf.R6). Digits 5-8 are unconfirmed in the source.
var regions = map[byte][]string{
	'0': {"RS"},
	'1': {"DF", "GO", "MS", "MT", "TO"},
	'2': {"AC", "AM", "AP", "PA", "RO", "RR"},
	'3': {"CE", "MA", "PI"},
	'4': {"AL", "PB", "PE", "RN"},
	'5': {"BA", "SE"},
	'6': {"MG"},
	'7': {"ES", "RJ"},
	'8': {"SP"},
	'9': {"PR", "SC"},
}

// FormatOption configures Format. Each function has its own option type, so an option cannot be
// passed to the wrong function.
type FormatOption func(*formatOptions)

type formatOptions struct {
	obfuscate bool
}

// WithObfuscate returns the obfuscated form ***.ddd.ddd-** (cpf.R8).
func WithObfuscate(on bool) FormatOption {
	return func(o *formatOptions) { o.obfuscate = on }
}

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	formatted bool
}

// WithFormatted returns the masked form ddd.ddd.ddd-dd instead of the 11 digits (cpf.R10).
func WithFormatted(on bool) GenerateOption {
	return func(o *generateOptions) { o.formatted = on }
}

// Info is the result of GetInfo.
type Info struct {
	FiscalRegion string   `json:"fiscalRegion"`
	States       []string `json:"states"`
}

// IsValid reports whether v is a valid CPF: 11 digits, both check digits (cpf.R3, cpf.R4), not all the same (cpf.R5).
func IsValid(v string) bool {
	s, ok := norm.Canonical(v, shape)
	return ok && valid(s)
}

// Format returns ddd.ddd.ddd-dd, or the obfuscated form. It checks the shape only (C-SIG-2).
func Format(v string, opts ...FormatOption) (string, error) {
	var o formatOptions
	for _, opt := range opts {
		opt(&o)
	}
	s, err := norm.Require("cpf.format", v, shape)
	if err != nil {
		return "", err
	}
	if o.obfuscate {
		s = "***" + s[3:9] + "**"
	}
	return check.Mask(mask, s), nil
}

// Parse returns the 11-digit canonical form. It checks the shape only (cpf.R9).
func Parse(v string) (string, error) {
	return norm.Require("cpf.parse", v, shape)
}

// Generate returns a random valid CPF, canonical unless WithFormatted(true). Test data only.
func Generate(opts ...GenerateOption) string {
	var o generateOptions
	for _, opt := range opts {
		opt(&o)
	}
	s := build()
	for !valid(s) {
		s = build()
	}
	if o.formatted {
		return check.Mask(mask, s)
	}
	return s
}

// GetInfo returns the fiscal region (9th digit) and its UFs of a valid CPF (cpf.R6).
func GetInfo(v string) (Info, error) {
	s, err := norm.Require("cpf.getInfo", v, shape)
	if err != nil {
		return Info{}, err
	}
	if !valid(s) {
		return Info{}, norm.Fail(brasilinterface.KindInvalidCheckDigit, "cpf.getInfo", "check digits do not match")
	}
	return Info{FiscalRegion: s[8:9], States: slices.Clone(regions[s[8]])}, nil
}

func valid(s string) bool {
	return !check.AllSame(s) && checkDigits(s)
}

// checkDigits reports whether DV1 (position 10) and DV2 (position 11) match (cpf.R3, cpf.R4).
func checkDigits(s string) bool {
	dv1 := check.Mod11(check.WeightedSum(s, w1))
	dv2 := check.Mod11(check.WeightedSum(s, w2))
	return dv1 == check.Value(s[9]) && dv2 == check.Value(s[10])
}

func build() string {
	base := check.Chars(9, check.Decimal)
	s := base + strconv.Itoa(check.Mod11(check.WeightedSum(base, w1)))
	return s + strconv.Itoa(check.Mod11(check.WeightedSum(s, w2)))
}
