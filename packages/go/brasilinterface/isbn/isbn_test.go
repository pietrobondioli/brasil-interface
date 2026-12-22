package isbn_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/isbn"
)

// isbnHyphenated is a valid ISBN-13 with hyphens.
const isbnHyphenated = "978-92-95055-12-4"

func TestIsValidAcceptsPrefix978And979WithTheCheckDigitRight(t *testing.T) {
	t.Parallel()
	valid := []string{
		isbnHyphenated, "9780306406157", "9791032305690", "9780000000040", "978-0-306-40615-7",
		"978 0306406157", "9780306406157 ",
	}
	for _, v := range valid {
		if !isbn.IsValid(v) {
			t.Errorf("IsValid(%q) = false", v)
		}
	}
}

func TestIsValidRejectsAWrongCheckDigit(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"9780306406158", "9780000000041"} {
		if isbn.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestIsValidRejectsAnyPrefixOtherThan978And979(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"9770306406157", "1234567890123", "9800306406157"} {
		if isbn.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestIsValidRejectsIsbn10AndOtherLengths(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"0306406152", "030640615X", "978030640615", "97803064061577"} {
		if isbn.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestIsValidRemovesHyphensAndSpacesOnlyAndRejectsOtherCharacters(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"978.0306406157", "９７８０３０６４０６１５７", "978/0306406157", "978_0306406157"} {
		if isbn.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestIsValidRejectsEmptyAndOverlongValues(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"", "   ", strings.Repeat("9", 257)} {
		if isbn.IsValid(v) {
			t.Errorf("IsValid(%d code points) = true", len([]rune(v)))
		}
	}
}

func TestFormatAndParseGiveTheThirteenDigitsWithNoCheck(t *testing.T) {
	t.Parallel()
	cases := map[string]string{
		isbnHyphenated:      "9789295055124",
		"978 92 95055 12 4": "9789295055124",
		"9780306406158":     "9780306406158",
		"9770306406157":     "9770306406157",
	}
	for v, want := range cases {
		if got, err := isbn.Format(v); err != nil || got != want {
			t.Errorf("Format(%q) = %q, %v, want %q", v, got, err, want)
		}
		if got, err := isbn.Parse(v); err != nil || got != want {
			t.Errorf("Parse(%q) = %q, %v, want %q", v, got, err, want)
		}
	}
}

func TestFormatAndParseRejectTheWrongShape(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"0306406152", "030640615X", ""} {
		if _, err := isbn.Format(v); err == nil {
			t.Errorf("Format(%q) returned no error", v)
		}
		if _, err := isbn.Parse(v); err == nil {
			t.Errorf("Parse(%q) returned no error", v)
		}
	}
	_, err := isbn.Format("0306406152")
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidInput || lib.Rule != "isbn.R1" {
		t.Errorf("Format(ISBN-10) = %v, want invalid_input isbn.R1", err)
	}
}

func TestGetInfoReturnsTheCanonicalPrefixAndCheckDigit(t *testing.T) {
	t.Parallel()
	cases := map[string]isbn.Info{
		"9780306406157": {Canonical: "9780306406157", Prefix: "978", CheckDigit: "7"},
		"9791032305690": {Canonical: "9791032305690", Prefix: "979", CheckDigit: "0"},
		isbnHyphenated:  {Canonical: "9789295055124", Prefix: "978", CheckDigit: "4"},
		"9780000000040": {Canonical: "9780000000040", Prefix: "978", CheckDigit: "0"},
	}
	for v, want := range cases {
		got, err := isbn.GetInfo(v)
		if err != nil || got != want {
			t.Errorf("GetInfo(%q) = %+v, %v, want %+v", v, got, err, want)
		}
	}
}

func TestGetInfoNamesTheRuleForEachError(t *testing.T) {
	t.Parallel()
	cases := map[string]struct {
		value string
		kind  brasilinterface.Kind
		rule  string
	}{
		"wrong prefix": {"9770306406157", brasilinterface.KindInvalidInput, "isbn.R3"},
		"bad digit":    {"9780306406158", brasilinterface.KindInvalidCheckDigit, "isbn.R4"},
		"empty":        {"", brasilinterface.KindInvalidInput, "isbn.R1"},
	}
	for name, c := range cases {
		_, err := isbn.GetInfo(c.value)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != c.kind || lib.Rule != c.rule || lib.Function != "isbn.getInfo" {
			t.Errorf("%s: GetInfo(%q) = %v, want %s %s", name, c.value, err, c.kind, c.rule)
		}
	}
}
