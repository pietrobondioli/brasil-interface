// Package norm is the identifier normalisation every domain package shares (conventions C-NORM-2 to C-NORM-8).
package norm

import (
	"slices"
	"strings"
	"unicode/utf8"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
)

// maxRunes is the input cap in code points, checked before any other work (C-NORM-8).
const maxRunes = 256

// Shape is what normalisation keeps of one identifier.
type Shape struct {
	Separators string // removed anywhere in the value (C-NORM-3)
	Upper      bool   // fold ASCII a-z to A-Z before the checks (C-NORM-5)
	Alphabet   string // every canonical byte is one of these ASCII characters
	DigitTail  int    // the last DigitTail bytes must be ASCII digits (CNPJ positions 13-14)
	Lengths    []int  // accepted canonical lengths in bytes (the canonical form is ASCII)
}

// Canonical returns the canonical form of v, or false when v does not have the shape.
func Canonical(v string, s Shape) (string, bool) {
	if utf8.RuneCountInString(v) > maxRunes {
		return "", false
	}
	c := fold(v, s)
	if !slices.Contains(s.Lengths, len(c)) || !inAlphabet(c, s.Alphabet) || !digitsAtEnd(c, s.DigitTail) {
		return "", false
	}
	return c, true
}

// fold trims white space, drops the separators and folds ASCII lower case to upper case.
func fold(v string, s Shape) string {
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
func Require(fn, v string, s Shape) (string, error) {
	c, ok := Canonical(v, s)
	if !ok {
		return "", Fail(brasilinterface.KindInvalidInput, fn, "value has the wrong shape")
	}
	return c, nil
}

// Fail returns the library error of the given kind for function fn.
func Fail(kind brasilinterface.Kind, fn, msg string) error {
	return &brasilinterface.Error{Kind: kind, Function: fn, Message: fn + ": " + msg}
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
