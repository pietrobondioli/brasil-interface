package text_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/text"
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

func TestRejectsBytesThatAreNotUTF8(t *testing.T) {
	t.Parallel()
	for _, value := range []string{"\xff", "a\xed\xa0\x80", "\xc3"} {
		_, err := text.Capitalize(value)
		assertInvalidText(t, value, err)
		_, err = text.RemoveAccents(value)
		assertInvalidText(t, value, err)
	}
	if got, err := text.Capitalize("\U0001F600a"); err != nil || got != "\U0001F600a" {
		t.Errorf("a valid astral code point: got %q, %v", got, err)
	}
}

func assertInvalidText(t *testing.T, value string, err error) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) || e.Kind != brasilinterface.KindInvalidInput || e.Rule != "text.R5" {
		t.Errorf("%q: got %v, want invalid_input text.R5", value, err)
	}
}
