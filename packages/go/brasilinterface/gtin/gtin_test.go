package gtin_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/gtin"
)

// gtin12 and gtin14 are a GTIN-12 and a GTIN-14 with their check digits right.
const (
	gtin12 = "036000291452"
	gtin14 = "04006381333931"
)

func TestIsValidAcceptsEachLengthWithTheCheckDigitRight(t *testing.T) {
	t.Parallel()
	valid := []string{
		"73513537", gtin12, "6291041500213", "10614141000415", "4006381333931", gtin14,
		"4 006 381 333 931", "  4006381333931\t",
	}
	for _, v := range valid {
		if !gtin.IsValid(v) {
			t.Errorf("IsValid(%q) = false", v)
		}
	}
}

func TestIsValidRejectsAWrongCheckDigit(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"6291041500214", "73513538", "6291041500210", "50000058"} {
		if gtin.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestZeroSumGivesCheckDigitZeroNotTen(t *testing.T) {
	t.Parallel()
	if !gtin.IsValid("50000050") || !gtin.IsValid("00000000") {
		t.Error("a zero weighted sum must give check digit 0")
	}
	if got, err := gtin.GetInfo("50000050"); err != nil || got.CheckDigit != "0" {
		t.Errorf("GetInfo(50000050) = %+v, %v", got, err)
	}
}

func TestIsValidRejectsOtherLengths(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"1234567", "123456789", "1234567890", "36000291452", "123456789012345"} {
		if gtin.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestIsValidRemovesSpacesOnlyAndRejectsOtherCharacters(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"4006-381-333931", "4006.381.333931", "４００６３８１３３３９３１", "4006/381/333931"} {
		if gtin.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestIsValidRejectsEmptyAndOverlongValues(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"", "   ", strings.Repeat("0", 257)} {
		if gtin.IsValid(v) {
			t.Errorf("IsValid(%d code points) = true", len([]rune(v)))
		}
	}
}

func TestGetInfoReturnsTheTypeValueAndCheckDigit(t *testing.T) {
	t.Parallel()
	cases := map[string]gtin.Info{
		"73513537":          {Type: "GTIN-8", Value: "73513537", CheckDigit: "7"},
		gtin12:              {Type: "GTIN-12", Value: gtin12, CheckDigit: "2"},
		"6291041500213":     {Type: "GTIN-13", Value: "6291041500213", CheckDigit: "3"},
		gtin14:              {Type: "GTIN-14", Value: gtin14, CheckDigit: "1"},
		"4 006 381 333 931": {Type: "GTIN-13", Value: "4006381333931", CheckDigit: "1"},
	}
	for v, want := range cases {
		got, err := gtin.GetInfo(v)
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
		"wrong length": {"1234567", brasilinterface.KindInvalidInput, "gtin.R1"},
		"empty":        {"", brasilinterface.KindInvalidInput, "gtin.R1"},
		"bad digit":    {"6291041500214", brasilinterface.KindInvalidCheckDigit, "gtin.R3"},
	}
	for name, c := range cases {
		_, err := gtin.GetInfo(c.value)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != c.kind || lib.Rule != c.rule || lib.Function != "gtin.getInfo" {
			t.Errorf("%s: GetInfo(%q) = %v, want %s %s", name, c.value, err, c.kind, c.rule)
		}
	}
}
