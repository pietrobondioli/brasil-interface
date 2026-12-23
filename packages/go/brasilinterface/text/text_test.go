package text_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/text"
)

func TestCapitalizeChangesOnlyTheFirstLetter(t *testing.T) {
	t.Parallel()
	cases := map[string]string{
		"josé da silva": "José da silva",
		"ápice":         "Ápice",
		"ação":          "Ação",
		"çá":            "Çá",
		"ı":             "ı",
		"ßa":            "ßa",
		"1a":            "1a",
		"  x":           "  x",
		"\U00010428a":   "\U00010428a",
		"":              "",
		"\xffa":         "\xffa",
	}
	for value, want := range cases {
		got, err := text.Capitalize(value)
		if err != nil || got != want {
			t.Errorf("Capitalize(%q) = %q, %v; want %q", value, got, err, want)
		}
	}
}

func TestRemoveAccentsFoldsTheTableAndNothingElse(t *testing.T) {
	t.Parallel()
	cases := map[string]string{
		"ação":           "acao",
		"AÇÃO":           "ACAO",
		"áàâãçôéêíóõúü":  "aaaacoeeioouu",
		"ÁÀÂÃÄÇÉÊÍÓÔÕÚÜ": "AAAAACEEIOOOUU",
		"ı ß ñ":          "ı ß ñ",
		"a\U00010428":    "a\U00010428",
		"a\u0301":        "a\u0301",
		"":               "",
		"\xffação":       "\xffacao",
	}
	for value, want := range cases {
		got, err := text.RemoveAccents(value)
		if err != nil || got != want {
			t.Errorf("RemoveAccents(%q) = %q, %v; want %q", value, got, err, want)
		}
	}
}

func TestCapsTheLengthAtTwoHundredFiftySixCodePoints(t *testing.T) {
	t.Parallel()
	if _, err := text.Capitalize(strings.Repeat("a", 256)); err != nil {
		t.Errorf("256 code points: %v", err)
	}
	long := strings.Repeat("\U00010428", 257)
	for name, call := range map[string]func(string) (string, error){
		"capitalize":    text.Capitalize,
		"removeAccents": text.RemoveAccents,
	} {
		_, err := call(long)
		var e *brasilinterface.Error
		if !errors.As(err, &e) || e.Kind != brasilinterface.KindInvalidInput || e.Rule != "text.R5" {
			t.Errorf("%s over the cap: got %v, want invalid_input text.R5", name, err)
		}
	}
}
