// Package number writes whole numbers in Brazilian Portuguese words (number.R1 to R11).
//
// A number is a decimal string of ASCII digits, below 10^12 once leading zeros are dropped.
package number

import (
	"strconv"
	"strings"
	"unicode/utf8"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// maxDigits is the most digits of a number: below 10^12 (number.R10).
const maxDigits = 12

const (
	catorze  = "catorze"
	feminine = "feminine"
)

var (
	hundredNamesFeminine = [10]string{
		"", "cento", "duzentas", "trezentas", "quatrocentas",
		"quinhentas", "seiscentas", "setecentas", "oitocentas", "novecentas",
	}
	unitNames = [20]string{
		"", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove",
		"dez", "onze", "doze", "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove",
	}
	tensNames = [10]string{
		"", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa",
	}
	hundredNames = [10]string{
		"", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos",
		"seiscentos", "setecentos", "oitocentos", "novecentos",
	}
)

// names are the words that change with gender (number.R8): the hundreds, and 1 and 2 in the units.
type names struct {
	hundreds []string
	one, two string
}

var (
	masculineNames = names{hundredNames[:], "um", "dois"}
	feminineNames  = names{hundredNamesFeminine[:], "uma", "duas"}
)

// classes are the classes of three digits, largest first. one is the word for 1 in the class, many the scale
// word after any other count (number.R4, R7). The units have no scale word, so 1 there takes the gender of the words.
var classes = [4]struct{ one, many string }{
	{"um bilhão", " bilhões"},
	{"um milhão", " milhões"},
	{"mil", " mil"},
	{"", ""},
}

// Gender is the gender of the words (number.R8). The zero value is the default, masculine.
type Gender struct{ name string }

// Fourteen is how 14 is spelled (number.R9). The zero value is the default, quatorze.
type Fourteen struct{ name string }

// The values of Gender and Fourteen.
var (
	GenderMasculine  = Gender{"masculine"}
	GenderFeminine   = Gender{feminine}
	FourteenQuatorze = Fourteen{"quatorze"}
	FourteenCatorze  = Fourteen{catorze}
)

// ConvertToWordsOption configures ConvertToWords.
type ConvertToWordsOption func(*convertOptions)

type convertOptions struct {
	gender   Gender
	fourteen Fourteen
}

// WithGender sets the gender of the words: "uma" and "duas", and the hundreds, in the units and the mil class.
func WithGender(g Gender) ConvertToWordsOption {
	return func(o *convertOptions) { o.gender = g }
}

// WithFourteen sets how 14 is spelled in every place it appears.
func WithFourteen(f Fourteen) ConvertToWordsOption {
	return func(o *convertOptions) { o.fourteen = f }
}

// ConvertToWords writes the whole number in lower case words, for example "mil duzentos e cinco" (number.R1 to
// R11). Zero is "zero".
func ConvertToWords(value string, opts ...ConvertToWordsOption) (string, error) {
	o := norm.Options(opts)
	const fn = "number.convertToWords"
	text, ok := norm.Bounded(value)
	if !ok {
		if !utf8.ValidString(value) {
			return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "number.R1", "value is not valid UTF-8")
		}
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "number.R2", "value is over 256 code points")
	}
	if text == "" || !norm.Digits(text) {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "number.R1", "value is not digits")
	}
	digits := strings.TrimLeft(text, "0")
	if digits == "" {
		return "zero", nil
	}
	if len(digits) > maxDigits {
		msg := "value is ten to the twelfth or more"
		return "", norm.Fail(brasilinterface.KindOutOfRange, fn, "", "number.R10", msg)
	}
	return wordsOf(digits, o), nil
}

// wordsOf is a whole number from 1 to 10^12 - 1 in words, with the joins of number.R6.
func wordsOf(digits string, o convertOptions) string {
	rest := strings.Repeat("0", maxDigits-len(digits)) + digits
	words := ""
	for i, c := range classes {
		n, _ := strconv.Atoi(rest[3*i : 3*i+3])
		if n == 0 {
			continue
		}
		if words != "" {
			words += classSep(n, rest[3*i+3:])
		}
		words += classWords(n, c.one, c.many, namesOf(i, o.gender), o.fourteen)
	}
	return words
}

// namesOf is the gender of the words in class i. Only the units and the mil class take the feminine gender, never
// the bilhão and milhão classes (number.R8).
func namesOf(i int, gender Gender) names {
	if i >= 2 && gender.name == feminine {
		return feminineNames
	}
	return masculineNames
}

// classWords is one class in words: 1 is the class's own word when it has one, any other count is its number and
// scale (number.R5).
func classWords(n int, one, many string, ns names, f Fourteen) string {
	if n == 1 && one != "" {
		return one
	}
	return smallWords(n, ns, f) + many
}

// classSep joins a class of n to the classes before it. Only the last class takes "e", and only below 100 or in
// whole hundreds (number.R6). tail is the digits of the smaller classes.
func classSep(n int, tail string) string {
	if strings.Trim(tail, "0") == "" && (n < 100 || n%100 == 0) {
		return " e "
	}
	return " "
}

// smallWords is 1 to 999 in words (number.R5, R8, R9).
func smallWords(n int, ns names, f Fourteen) string {
	if n == 100 {
		return "cem"
	}
	rest := n % 100
	var tens, units string
	switch {
	case rest == 14 && f.name == catorze:
		units = catorze
	case rest < 20:
		units = unitWord(rest, ns)
	default:
		tens, units = tensNames[rest/10], unitWord(rest%10, ns)
	}
	return join(" e ", ns.hundreds[n/100], tens, units)
}

// unitWord is the word for 0 to 19 in the gender of the words (number.R8). Zero is no word.
func unitWord(n int, ns names) string {
	switch n {
	case 1:
		return ns.one
	case 2:
		return ns.two
	}
	return unitNames[n]
}

// join joins the parts that are not empty.
func join(sep string, parts ...string) string {
	var keep []string
	for _, p := range parts {
		if p != "" {
			keep = append(keep, p)
		}
	}
	return strings.Join(keep, sep)
}
