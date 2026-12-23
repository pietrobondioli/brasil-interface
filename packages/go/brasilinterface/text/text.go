// Package text capitalises the first letter of a text and removes its accents (text.R1 to R5).
package text

import (
	"unicode/utf8"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// maxRunes is the longest value, in code points, counted as given (C-NORM-8, DEC-271).
const maxRunes = 256

// upperOf and baseOf are the letter pairs of C-NORM-10: a letter to its upper-case pair, and an accented letter to
// its base letter. Nothing else changes case or folds (DEC-77).
var (
	upperOf = pairs("abcdefghijklmnopqrstuvwxyzáàâãäçéêíóôõúü", "ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÂÃÄÇÉÊÍÓÔÕÚÜ")
	baseOf  = pairs("áàâãäçéêíóôõúüÁÀÂÃÄÇÉÊÍÓÔÕÚÜ", "aaaaaceeiooouuAAAAACEEIOOOUU")
)

// pairs maps each rune of from to the rune of to at the same place.
func pairs(from, to string) map[rune]rune {
	f, t := []rune(from), []rune(to)
	m := make(map[rune]rune, len(f))
	for i, r := range f {
		m[r] = t[i]
	}
	return m
}

// Capitalize writes the first letter in upper case and the rest unchanged, for example "josé da silva" as "José da
// silva". Only the letters of C-NORM-10 change, so "ı" and "ß" do not (text.R1, R2). Over 256 code points is
// invalid_input (text.R5).
func Capitalize(value string) (string, error) {
	s, err := textOf("text.capitalize", value)
	if err != nil {
		return "", err
	}
	first, width := utf8.DecodeRuneInString(s)
	up, ok := upperOf[first]
	if !ok {
		return s, nil
	}
	return string(up) + s[width:], nil
}

// RemoveAccents folds the accented letters of C-NORM-10 to their base letter, for example "ação" as "acao". Nothing
// else changes (text.R3, R4). Over 256 code points is invalid_input (text.R5).
func RemoveAccents(value string) (string, error) {
	s, err := textOf("text.removeAccents", value)
	if err != nil {
		return "", err
	}
	var out []byte
	for i := 0; i < len(s); {
		r, width := utf8.DecodeRuneInString(s[i:])
		if base, ok := baseOf[r]; ok {
			out = utf8.AppendRune(out, base)
		} else {
			out = append(out, s[i:i+width]...)
		}
		i += width
	}
	return string(out), nil
}

// textOf is value when it is valid UTF-8 with at most 256 code points, or invalid_input for fn (text.R5). It is not
// trimmed. Bytes that are not UTF-8, encoded surrogates included, are not text (C-NORM-1).
func textOf(fn, value string) (string, error) {
	if !utf8.ValidString(value) {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "text.R5", "value is not valid UTF-8")
	}
	if utf8.RuneCountInString(value) > maxRunes {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "text.R5", "value is over 256 code points")
	}
	return value, nil
}
