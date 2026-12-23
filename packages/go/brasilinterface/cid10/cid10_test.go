package cid10_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cid10"
)

func ruleOf(t *testing.T, err error) string {
	t.Helper()
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidInput {
		t.Fatalf("error = %v, want invalid_input", err)
	}
	return lib.Rule
}

func TestIsValidAcceptsTheListWithOrWithoutTheDot(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"A00.0", "A000", " a00.0 ", "U80.1", "A09", "B99"} {
		if !cid10.IsValid(v) {
			t.Errorf("IsValid(%q) = false", v)
		}
	}
	bad := []string{"A00", "U80", "A.00", "A0000", "1A00", "A0O.0", "Ａ00.0", "", strings.Repeat("A", 257)}
	for _, v := range bad {
		if cid10.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestFormatAndParse(t *testing.T) {
	t.Parallel()
	if got, _ := cid10.Format("a000"); got != "A00.0" {
		t.Errorf("Format(a000) = %q", got)
	}
	if got, _ := cid10.Format("A09"); got != "A09" {
		t.Errorf("Format(A09) = %q", got)
	}
	if got, _ := cid10.Parse(" U80.1 "); got != "U801" {
		t.Errorf("Parse = %q", got)
	}
}

func TestMalformedValuesNameTheRuleTheyBreak(t *testing.T) {
	t.Parallel()
	_, err := cid10.Format("A!00")
	if got := ruleOf(t, err); got != "cid10.R2" {
		t.Errorf("symbol rule = %s, want cid10.R2", got)
	}
	for _, v := range []string{"A0O0", "A0000", "", strings.Repeat("A", 257)} {
		_, err := cid10.Parse(v)
		if got := ruleOf(t, err); got != "cid10.R1" {
			t.Errorf("Parse(%q) rule = %s, want cid10.R1", v, got)
		}
	}
}

func TestGetReturnsTheRecord(t *testing.T) {
	t.Parallel()
	a00, ok := cid10.Get("A00.0")
	if !ok || a00.Code != "A000" || a00.Classif != nil || a00.RestrSexo != nil || a00.CausaObito != nil {
		t.Fatalf("Get(A00.0) = %+v, %v", a00, ok)
	}
	for _, v := range []string{"A00", "", "1A00"} {
		if _, ok := cid10.Get(v); ok {
			t.Errorf("Get(%q) found a record", v)
		}
	}
}

func TestGetReturnsTheFlagsTheSourceGives(t *testing.T) {
	t.Parallel()
	d630, ok := cid10.Get("D630")
	if !ok || d630.Classif == nil || *d630.Classif != "*" {
		t.Fatalf("Get(D630) = %+v, %v: want CLASSIF *", d630, ok)
	}
	if a311, _ := cid10.Get("A311"); a311.CausaObito == nil || *a311.CausaObito != "N" {
		t.Errorf("Get(A311) CausaObito = %v, want N", a311.CausaObito)
	}
}
