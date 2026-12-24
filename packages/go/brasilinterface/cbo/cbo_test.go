package cbo_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cbo"
)

const (
	hyphenated = "6125-10"
	ruleR1     = "cbo.R1"
)

func ruleOf(t *testing.T, err error) string {
	t.Helper()
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidInput {
		t.Fatalf("error = %v, want invalid_input", err)
	}
	return lib.Rule
}

func TestIsValidAcceptsSixDigitsAndTheHyphenatedForm(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"612510", hyphenated, " 6 1 2 5 1 0 ", "6125 - 10", " 6125-10\t"} {
		if !cbo.IsValid(v) {
			t.Errorf("IsValid(%q) = false", v)
		}
	}
}

func TestFormatAndParse(t *testing.T) {
	t.Parallel()
	if got, err := cbo.Format("612510"); err != nil || got != hyphenated {
		t.Errorf("Format(612510) = %q, %v", got, err)
	}
	if got, err := cbo.Format(" " + hyphenated + " "); err != nil || got != hyphenated {
		t.Errorf("Format(6125-10) = %q, %v", got, err)
	}
	if got, err := cbo.Parse(" " + hyphenated + " "); err != nil || got != "612510" {
		t.Errorf("Parse = %q, %v", got, err)
	}
}

func TestSymbolsNameCboR2(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"6125.10", "612-510", "6125-1-0", "6125_10", "6125#10", "-612510"} {
		_, err := cbo.Format(v)
		if got := ruleOf(t, err); got != "cbo.R2" {
			t.Errorf("Format(%q) rule = %s, want cbo.R2", v, got)
		}
		if cbo.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestNonASCIIIsASymbolR2(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"６12510", "6125é0"} {
		_, err := cbo.Parse(v)
		if got := ruleOf(t, err); got != "cbo.R2" {
			t.Errorf("Parse(%q) rule = %s, want cbo.R2", v, got)
		}
		if cbo.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestWrongShapeNamesCboR1(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"", "61251", "6125100", "61251A", "6125-1"} {
		_, err := cbo.Parse(v)
		if got := ruleOf(t, err); got != ruleR1 {
			t.Errorf("Parse(%q) rule = %s, want cbo.R1", v, got)
		}
		if cbo.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestTheCapCountsBeforeTheTrim(t *testing.T) {
	t.Parallel()
	if !cbo.IsValid(strings.Repeat(" ", 250) + "010105") {
		t.Error("256 code points with spaces: IsValid = false")
	}
	_, err := cbo.Parse(strings.Repeat(" ", 251) + "010105")
	if got := ruleOf(t, err); got != ruleR1 {
		t.Errorf("257 code points: rule = %s, want cbo.R1", got)
	}
}

func TestGetReturnsTheRecord(t *testing.T) {
	t.Parallel()
	got, ok := cbo.Get(hyphenated)
	if !ok || got.Code != "612510" || got.Title == "" {
		t.Fatalf("Get(6125-10) = %+v, %v", got, ok)
	}
	for _, v := range []string{"999999", "61251", "6125.10", ""} {
		if _, ok := cbo.Get(v); ok {
			t.Errorf("Get(%q) found a record", v)
		}
	}
}

func TestTableHasEveryRowAndEachIsFound(t *testing.T) {
	t.Parallel()
	rows := cbo.Rows()
	if len(rows) != 2694 {
		t.Fatalf("table has %d rows, want 2694", len(rows))
	}
	for _, r := range rows {
		got, ok := cbo.Get(r.Code)
		if !ok || got != r || !cbo.IsValid(r.Code) {
			t.Errorf("row %s: Get = %+v, %v", r.Code, got, ok)
		}
	}
}

func TestInvalidUTF8IsCboR1(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"\xff", "6125\xc3", "612510\xff"} {
		if _, err := cbo.Format(v); ruleOf(t, err) != ruleR1 {
			t.Errorf("Format(%q) rule = %s, want cbo.R1", v, ruleOf(t, err))
		}
		if cbo.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
		if _, ok := cbo.Get(v); ok {
			t.Errorf("Get(%q) found a record", v)
		}
	}
}
