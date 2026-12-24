// Package currency formats amounts in reais and writes them in Portuguese words (currency.R1 to R23).
//
// An amount is a decimal string: ASCII digits, an optional point, and one or two digits after it. Money is
// never a float, and nothing is rounded.
package currency

import (
	"regexp"
	"strconv"
	"strings"
	"unicode/utf8"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// maxDigits is the most digits of the integer part: one trillion is out of range (currency.R16).
const maxDigits = 12

var (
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

// classes are the classes of three digits, largest first. one is the word for 1 in the class, many the scale
// word after any other count.
var classes = [4]struct{ one, many string }{
	{"um bilhão", " bilhões"},
	{"um milhão", " milhões"},
	{"mil", " mil"},
	{"um", ""},
}

// Fourteen is how 14 is spelled (currency.R13). The zero value is the default, quatorze.
type Fourteen struct{ name string }

// catorze is the name of FourteenCatorze, and the word it stands for.
const catorze = "catorze"

// The values of Fourteen.
var (
	FourteenQuatorze = Fourteen{"quatorze"}
	FourteenCatorze  = Fourteen{catorze}
)

// ConvertToWordsOption configures ConvertToWords.
type ConvertToWordsOption func(*convertOptions)

type convertOptions struct {
	fourteen Fourteen
}

// WithFourteen sets how 14 is spelled in every class.
func WithFourteen(f Fourteen) ConvertToWordsOption {
	return func(o *convertOptions) { o.fourteen = f }
}

// Format returns the amount as R$ 1.234,56: a space after R$, a point every three digits, a decimal comma and
// two digits (currency.R3, R4).
func Format(value string) (string, error) {
	whole, cents, err := amount("currency.format", value)
	if err != nil {
		return "", err
	}
	return "R$ " + group(whole) + "," + cents, nil
}

// ConvertToWords writes the amount in lower case words, for example "mil e duzentos reais e um centavo"
// (currency.R6 to R19).
func ConvertToWords(value string, opts ...ConvertToWordsOption) (string, error) {
	o := norm.Options(opts)
	const fn = "currency.convertToWords"
	whole, cents, err := amount(fn, value)
	if err != nil {
		return "", err
	}
	if len(whole) > maxDigits {
		return "", norm.Fail(brasilinterface.KindOutOfRange, fn, "", "currency.R16", "value is one trillion or more")
	}
	words := join(" e ", reais(whole, o.fourteen), centavos(cents, o.fourteen))
	if words == "" {
		return "zero reais", nil
	}
	return words, nil
}

// displayRe is the display form, R$ 1.234,56 (currency.R20, R21). groupedRe is the same shape with any dots, to
// tell a misplaced thousands dot (R21) from any other shape (R20).
var (
	displayRe = regexp.MustCompile(`\A(?:R\$ )?(\d{1,3}(?:\.\d{3})+|\d+),(\d{2})\z`)
	groupedRe = regexp.MustCompile(`\A(?:R\$ )?[0-9.]+,\d{2}\z`)
)

// Parse returns the canonical form of a display amount: "R$ 1.234,56" is "1234.56", with no grouping and one zero
// before the point at most (currency.R19 to R23). The value is trimmed first. Any other shape is invalid_input.
func Parse(value string) (string, error) {
	const fn = "currency.parse"
	s, ok := norm.Bounded(value)
	if !ok {
		return "", tooLong(fn, value)
	}
	m := displayRe.FindStringSubmatch(s)
	if m == nil {
		rule := "currency.R20"
		if groupedRe.MatchString(s) {
			rule = "currency.R21"
		}
		if strings.Contains(s, "-") {
			rule = "currency.R23"
		}
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule, "value is not an amount like R$ 1.234,56")
	}
	whole := strings.TrimLeft(strings.ReplaceAll(m[1], ".", ""), "0")
	if whole == "" {
		whole = "0"
	}
	return whole + "." + m[2], nil
}

// tooLong is the rule of a value that is not valid UTF-8 (R20) or is over the cap (R23).
func tooLong(fn, value string) error {
	if !utf8.ValidString(value) {
		return norm.Fail(brasilinterface.KindInvalidInput, fn, "", "currency.R20", "value is not valid UTF-8")
	}
	return norm.Fail(brasilinterface.KindInvalidInput, fn, "", "currency.R23", "value is over 256 code points")
}

// reais is the integer part in words, with its currency word. Zero has none (currency.R8, R15).
func reais(whole string, f Fourteen) string {
	if whole == "0" {
		return ""
	}
	if whole == "1" {
		return "um real"
	}
	return wholeWords(whole, f) + " reais"
}

// centavos is the centavos in words, with their currency word. Zero has none (currency.R8).
func centavos(cents string, f Fourteen) string {
	if cents == "00" {
		return ""
	}
	if cents == "01" {
		return "um centavo"
	}
	n, _ := strconv.Atoi(cents)
	return smallWords(n, f) + " centavos"
}

// amount is the whole reais with no leading zeros, and two digits of centavos (currency.R1, R2, R19).
func amount(fn, value string) (whole, cents string, err error) {
	text, ok := norm.Bounded(value)
	whole, cents, point := strings.Cut(text, ".")
	if !point {
		cents = "00"
	}
	if !ok || whole == "" || (len(cents) != 1 && len(cents) != 2) || !norm.Digits(whole) || !norm.Digits(cents) {
		return "", "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "currency.R1", "value is not an amount")
	}
	if len(cents) == 1 {
		cents += "0"
	}
	whole = strings.TrimLeft(whole, "0")
	if whole == "" {
		whole = "0"
	}
	return whole, cents, nil
}

// group puts a point between each three digits of whole, from the right.
func group(whole string) string {
	var out []byte
	for i := range len(whole) {
		if i > 0 && (len(whole)-i)%3 == 0 {
			out = append(out, '.')
		}
		out = append(out, whole[i])
	}
	return string(out)
}

// smallWords is 1 to 999 in words (currency.R9, R11, R13). It reads the name of f, not FourteenCatorze, which a
// program can assign to.
func smallWords(n int, f Fourteen) string {
	if n == 100 {
		return "cem"
	}
	rest := n % 100
	var tens, units string
	switch {
	case rest == 14 && f.name == catorze:
		units = catorze
	case rest < 20:
		units = unitNames[rest]
	default:
		tens, units = tensNames[rest/10], unitNames[rest%10]
	}
	return join(" e ", hundredNames[n/100], tens, units)
}

// wholeWords is a whole number of reais from 2 to 999 billion, in words (currency.R9 to R13). whole has at most
// maxDigits digits and no leading zero.
func wholeWords(whole string, f Fourteen) string {
	rest := strings.Repeat("0", maxDigits-len(whole)) + whole
	words := ""
	for i, c := range classes {
		n, _ := strconv.Atoi(rest[3*i : 3*i+3])
		if n == 0 {
			continue
		}
		words = join(classSep(n, rest[3*i+3:]), words, classWords(n, c.one, c.many, f))
	}
	// An exact million or billion takes "de" before reais (R12).
	if strings.HasSuffix(rest, "000000") {
		words += " de"
	}
	return words
}

// classWords is one class in words: 1 is the class's own word, any other count is its number and scale.
func classWords(n int, one, many string, f Fourteen) string {
	if n == 1 {
		return one
	}
	return smallWords(n, f) + many
}

// classSep joins a class of n to the classes before it. Only the last class takes "e", and only below 100 or in
// whole hundreds (R11). tail is the digits of the smaller classes.
func classSep(n int, tail string) string {
	if strings.Trim(tail, "0") == "" && (n < 100 || n%100 == 0) {
		return " e "
	}
	return " "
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
