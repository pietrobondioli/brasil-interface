// Package norm is the identifier normalisation every domain package shares (conventions C-NORM-2 to C-NORM-8).
package norm

import (
	"slices"
	"strings"
	"unicode/utf8"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
)

// maxRunes is the input cap in code points, checked before any other work (C-NORM-8).
const maxRunes = 256

// Shape is what normalisation keeps of one identifier.
type Shape struct {
	Separators   string // removed anywhere in the value (C-NORM-3)
	Upper        bool   // fold ASCII a-z to A-Z before the checks (C-NORM-5)
	Alphabet     string // every canonical byte is one of these ASCII characters
	DigitTail    int    // the last DigitTail bytes must be ASCII digits (CNPJ positions 13-14)
	Lengths      []int  // accepted canonical lengths in bytes (the canonical form is ASCII)
	AnyLength    bool   // any non-empty canonical length instead of Lengths (rg.R8)
	Rule         string // the rule a value of the right shape but a wrong pattern breaks, e.g. cpf.R1
	SymbolRule   string // the rule a symbol breaks (C-NORM-3); "" is Rule
	AlphabetRule string // the rule an ASCII letter or digit outside Alphabet breaks (C-NORM-4); "" is Rule
	LengthRule   string // the rule a length, type or cap breaks (C-NORM-1, C-NORM-7, C-NORM-8); "" is Rule
}

// notText reports whether v is not a value: over the C-NORM-8 cap, or not valid UTF-8 (C-NORM-1).
func notText(v string) bool {
	return !utf8.ValidString(v) || utf8.RuneCountInString(v) > maxRunes
}

// Canonical returns the canonical form of v, or false when v does not have the shape.
func Canonical(v string, s *Shape) (string, bool) {
	if notText(v) {
		return "", false
	}
	c := Fold(v, s)
	if !lengthOK(c, s) || !inAlphabet(c, s.Alphabet) || !digitsAtEnd(c, s.DigitTail) {
		return "", false
	}
	return c, true
}

// lengthOK reports whether c has an accepted length: any non-empty one when s.AnyLength, else one of s.Lengths.
func lengthOK(c string, s *Shape) bool {
	if s.AnyLength {
		return c != ""
	}
	return slices.Contains(s.Lengths, len(c))
}

// Reason is the rule that breaks a value Canonical refuses, checked in this order: the cap, the UTF-8 and the length of
// the value as given (LengthRule), then the first symbol anywhere in it (SymbolRule), then the first ASCII letter or
// digit outside Alphabet (AlphabetRule), then the canonical length (LengthRule). A value that passes all of them
// breaks Rule. A symbol is every character that is not an ASCII letter or digit and not a separator, so a non-ASCII
// byte is one.
func Reason(v string, s *Shape) string {
	if notText(v) {
		return s.rule(s.LengthRule)
	}
	c := Fold(v, s)
	switch {
	case !allASCIIAlnum(c):
		return s.rule(s.SymbolRule)
	case !inAlphabet(c, s.Alphabet):
		return s.rule(s.AlphabetRule)
	case lengthOK(c, s):
		return s.Rule
	}
	return s.rule(s.LengthRule)
}

// rule is r, or the shape rule when r is "" (a step the domain does not name breaks Rule).
func (s *Shape) rule(r string) string {
	if r == "" {
		return s.Rule
	}
	return r
}

// ASCIIAlnum reports whether r is an ASCII letter or digit. Any other character is a symbol (C-NORM-3), a non-ASCII
// letter or digit included.
func ASCIIAlnum(r rune) bool {
	return ('0' <= r && r <= '9') || ('a' <= r && r <= 'z') || ('A' <= r && r <= 'Z')
}

// allASCIIAlnum reports whether every character of c is an ASCIIAlnum.
func allASCIIAlnum(c string) bool {
	for _, r := range c {
		if !ASCIIAlnum(r) {
			return false
		}
	}
	return true
}

// Fold trims white space, drops the separators and folds ASCII lower case to upper case.
func Fold(v string, s *Shape) string {
	var b []byte
	for _, r := range strings.TrimFunc(v, isWhiteSpace) {
		if strings.ContainsRune(s.Separators, r) {
			continue
		}
		if s.Upper && r >= 'a' && r <= 'z' {
			r -= 'a' - 'A'
		}
		b = utf8.AppendRune(b, r)
	}
	return string(b)
}

func inAlphabet(c, alphabet string) bool {
	for i := range len(c) {
		if strings.IndexByte(alphabet, c[i]) < 0 {
			return false
		}
	}
	return true
}

func digitsAtEnd(c string, n int) bool {
	for i := max(0, len(c)-n); i < len(c); i++ {
		if c[i] < '0' || c[i] > '9' {
			return false
		}
	}
	return true
}

// Require is Canonical for a public function: a value of the wrong shape is invalid_input for fn.
func Require(fn, v string, s *Shape) (string, error) {
	c, ok := Canonical(v, s)
	if !ok {
		return "", Fail(brasilinterface.KindInvalidInput, fn, "", Reason(v, s), "value has the wrong shape")
	}
	return c, nil
}

// Optional is the table cell s as a pointer, or nil when the cell is empty (an absent end date, DEC-245).
func Optional(s string) *string {
	if s == "" {
		return nil
	}
	return &s
}

// Fail returns the library error of the given kind for function fn. field names the argument, option or record
// field that is wrong, and is "" for every kind but invalid_argument. rule is the rule that failed.
func Fail(kind brasilinterface.Kind, fn, field, rule, msg string) error {
	return &brasilinterface.Error{Kind: kind, Function: fn, Message: fn + ": " + msg, Rule: rule, Field: field}
}

// isWhiteSpace is Unicode White_Space, written out so no platform trim is involved (C-NORM-2).
func isWhiteSpace(r rune) bool {
	switch {
	case r >= 0x09 && r <= 0x0d, r == 0x20, r == 0x85, r == 0xa0, r == 0x1680,
		r >= 0x2000 && r <= 0x200a, r == 0x2028, r == 0x2029, r == 0x202f, r == 0x205f, r == 0x3000:
		return true
	}
	return false
}

// Bounded is v without the C-NORM-2 spaces at its ends, or false when v is over the C-NORM-8 cap or is not valid
// UTF-8. For a lookup, such a key is simply none, so the caller does not need the error.
func Bounded(v string) (string, bool) {
	if notText(v) {
		return "", false
	}
	return strings.TrimFunc(v, isWhiteSpace), true
}

// Collapse is v with each run of C-NORM-2 spaces, at the ends included, replaced by one U+0020 (municipality.R3).
func Collapse(v string) string {
	return strings.Join(strings.FieldsFunc(v, isWhiteSpace), " ")
}

// ufs is the 27 UF codes (C-NORM-9).
var ufs = []string{
	"AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR",
	"PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
}

// FoldName is name in the form two names are compared in: trimmed, one space between words, no accents, ASCII
// lower case (C-NORM-10, municipality.R3, state.R7).
func FoldName(name string) string {
	return strings.Map(func(r rune) rune {
		switch r {
		case 'á', 'à', 'â', 'ã', 'ä', 'Á', 'À', 'Â', 'Ã', 'Ä':
			return 'a'
		case 'ç', 'Ç':
			return 'c'
		case 'é', 'ê', 'É', 'Ê':
			return 'e'
		case 'í', 'Í':
			return 'i'
		case 'ó', 'ô', 'õ', 'Ó', 'Ô', 'Õ':
			return 'o'
		case 'ú', 'ü', 'Ú', 'Ü':
			return 'u'
		}
		if r >= 'A' && r <= 'Z' {
			return r + ('a' - 'A')
		}
		return r
	}, Collapse(name))
}

// Upper is v trimmed, with ASCII letters upper-cased and no cap. A UF or a region is not an identifier, so it has
// no 256 code point limit (C-NORM-8). Only ASCII case is folded, so the long s (U+017F) is not an S.
func Upper(v string) string {
	b := []byte(Trim(v))
	for i, c := range b {
		if c >= 'a' && c <= 'z' {
			b[i] = c - ('a' - 'A')
		}
	}
	return string(b)
}

// UF is the canonical UF of v (Upper). Any other value is invalid_argument for fn.
func UF(fn, v string) (string, error) {
	code := Upper(v)
	if !slices.Contains(ufs, code) {
		return "", Fail(brasilinterface.KindInvalidArgument, fn, "uf", "C-NORM-9", "uf is not one of the 27 codes")
	}
	return code, nil
}

// Digits reports whether s is ASCII digits only (C-NORM-4). An empty s is true.
func Digits(s string) bool {
	for i := range len(s) {
		if s[i] < '0' || s[i] > '9' {
			return false
		}
	}
	return true
}

// Trim is v without the C-NORM-2 spaces at its ends. Unlike strings.TrimSpace it keeps U+FEFF and U+001C to U+001F.
func Trim(v string) string {
	return strings.TrimFunc(v, isWhiteSpace)
}

// Options is the options of a call, from the zero O. A nil option is an absent one (C-OPT-2).
func Options[O any, F ~func(*O)](opts []F) O {
	var o O
	for _, opt := range opts {
		if opt != nil {
			opt(&o)
		}
	}
	return o
}
