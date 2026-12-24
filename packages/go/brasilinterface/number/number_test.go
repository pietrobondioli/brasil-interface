package number_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/number"
)

const ruleR1 = "number.R1"

func TestConvertToWordsWritesTheClassesAndTheJoins(t *testing.T) {
	t.Parallel()
	cases := map[string]string{
		"000":              "zero",
		"1":                "um",
		"100":              "cem",
		"101":              "cento e um",
		"200":              "duzentos",
		"20":               "vinte",
		"21":               "vinte e um",
		"1205":             "mil duzentos e cinco",
		"1000":             "mil",
		"1000000":          "um milhão",
		"2000000001":       "dois bilhões e um",
		"999000000000":     "novecentos e noventa e nove bilhões",
		"1001001":          "um milhão mil e um",
		"1000101":          "um milhão cento e um",
		"5000100":          "cinco milhões e cem",
		"2015":             "dois mil e quinze",
		"0000000000000001": "um",
		"999999999999": "novecentos e noventa e nove bilhões novecentos e noventa e nove milhões " +
			"novecentos e noventa e nove mil novecentos e noventa e nove",
	}
	for value, want := range cases {
		got, err := number.ConvertToWords(value)
		if err != nil || got != want {
			t.Errorf("ConvertToWords(%q) = %q, %v; want %q", value, got, err, want)
		}
	}
}

func TestTrimsTheValue(t *testing.T) {
	t.Parallel()
	if got, err := number.ConvertToWords("  012 "); err != nil || got != "doze" {
		t.Errorf("ConvertToWords with spaces = %q, %v; want doze", got, err)
	}
}

func TestFourteenAndGender(t *testing.T) {
	t.Parallel()
	catorze := []number.ConvertToWordsOption{number.WithFourteen(number.FourteenCatorze)}
	feminine := []number.ConvertToWordsOption{number.WithGender(number.GenderFeminine)}
	cases := []struct {
		value string
		opts  []number.ConvertToWordsOption
		want  string
	}{
		{"14", nil, "quatorze"},
		{"14", catorze, "catorze"},
		{"114", catorze, "cento e catorze"},
		{"14", []number.ConvertToWordsOption{number.WithFourteen(number.FourteenQuatorze)}, "quatorze"},
		{"1", feminine, "uma"},
		{"2", feminine, "duas"},
		{"3", feminine, "três"},
		{"201001", feminine, "duzentas e uma mil e uma"},
		{"200000", feminine, "duzentas mil"},
		{"1000000", feminine, "um milhão"},
		{"2000000", feminine, "dois milhões"},
		{"100", feminine, "cem"},
		{"1", []number.ConvertToWordsOption{number.WithGender(number.GenderMasculine)}, "um"},
	}
	for _, c := range cases {
		got, err := number.ConvertToWords(c.value, c.opts...)
		if err != nil || got != c.want {
			t.Errorf("ConvertToWords(%q) = %q, %v; want %q", c.value, got, err, c.want)
		}
	}
}

func TestRejectsWhatIsNotWholeDigitsWithItsRule(t *testing.T) {
	t.Parallel()
	cases := map[string]struct {
		value string
		kind  brasilinterface.Kind
		rule  string
	}{
		"empty":        {"", brasilinterface.KindInvalidInput, ruleR1},
		"comma":        {"1,5", brasilinterface.KindInvalidInput, ruleR1},
		"space inside": {"1 000", brasilinterface.KindInvalidInput, ruleR1},
		"sign":         {"-1", brasilinterface.KindInvalidInput, ruleR1},
		"too long":     {strings.Repeat("1", 257), brasilinterface.KindInvalidInput, "number.R2"},
		"trillion":     {"1000000000000", brasilinterface.KindOutOfRange, "number.R10"},
		"not UTF-8":    {"1\xff", brasilinterface.KindInvalidInput, ruleR1},
	}
	for name, c := range cases {
		_, err := number.ConvertToWords(c.value)
		var e *brasilinterface.Error
		if !errors.As(err, &e) || e.Kind != c.kind || e.Rule != c.rule || e.Function != "number.convertToWords" {
			t.Errorf("%s: got %v, want kind %v rule %s", name, err, c.kind, c.rule)
		}
	}
}
