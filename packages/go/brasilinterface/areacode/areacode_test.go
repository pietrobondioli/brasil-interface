package areacode_test

import (
	"errors"
	"slices"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/areacode"
)

func TestGetByMunicipalityCode(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{
		{"1100015", "69"},
		{" 1100 015 ", "69"},
		{"5300108", "61"},
	} {
		got, ok := areacode.GetByMunicipalityCode(c.in)
		if !ok || got != c.want {
			t.Errorf("GetByMunicipalityCode(%q) = %q, %v; want %q", c.in, got, ok, c.want)
		}
	}
	// Malformed, and well-formed but not a current municipality: none, never an error (C-NULL-1).
	for _, in := range []string{"", "abc", "110001", "11000150", "0000000"} {
		if got, ok := areacode.GetByMunicipalityCode(in); ok {
			t.Errorf("GetByMunicipalityCode(%q) = %q, want none", in, got)
		}
	}
}

func TestGetInfo(t *testing.T) {
	t.Parallel()
	got, err := areacode.GetInfo(" 6 1 ")
	if err != nil || got.Ddd != "61" || !slices.Equal(got.States, []string{"DF", "GO"}) {
		t.Fatalf("GetInfo(\" 6 1 \") = %+v, %v; want 61 with DF and GO", got, err)
	}
	got, err = areacode.GetInfo("11")
	if err != nil || got.Ddd != "11" || !slices.Equal(got.States, []string{"SP"}) {
		t.Fatalf("GetInfo(11) = %+v, %v; want 11 with SP", got, err)
	}
	wantError(t, errOf(areacode.GetInfo("1")), brasilinterface.KindInvalidInput, "areaCode.getInfo", "areaCode.R4")
	wantError(t, errOf(areacode.GetInfo("10")), brasilinterface.KindInvalidInput, "areaCode.getInfo", "areaCode.R1")
}

func TestListByState(t *testing.T) {
	t.Parallel()
	got, err := areacode.ListByState(" pr ")
	if err != nil || !slices.Equal(got, []string{"41", "42", "43", "44", "45", "46", "47", "49"}) {
		t.Fatalf("ListByState(\" pr \") = %v, %v; want the PR DDDs, sorted", got, err)
	}
	_, err = areacode.ListByState("XX")
	wantError(t, err, brasilinterface.KindInvalidArgument, "areaCode.listByState", "C-NORM-9")
}

// errOf is the error of a call that returns a value and an error.
func errOf(_ areacode.Info, err error) error {
	return err
}

// wantError checks that err is a library error of kind, raised by fn with rule (C-ERR-3). It never compares messages.
func wantError(t *testing.T, err error, kind brasilinterface.Kind, fn, rule string) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	if e.Kind != kind || e.Function != fn || e.Rule != rule {
		t.Fatalf("error = {%s %s %s}, want {%s %s %s}", e.Kind, e.Function, e.Rule, kind, fn, rule)
	}
}
