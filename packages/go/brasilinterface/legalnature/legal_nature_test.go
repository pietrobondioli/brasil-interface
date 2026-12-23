package legalnature_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/legalnature"
)

const ruleR8 = "legalNature.R8"

// wantError checks that err is an invalid library error raised by fn with rule (C-ERR-3). It never compares messages.
func wantError(t *testing.T, err error, kind brasilinterface.Kind, fn, rule, field string) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	if e.Kind != kind || e.Function != fn || e.Rule != rule || e.Field != field {
		t.Fatalf("error = {%s %s %s %s}, want {%s %s %s %s}",
			e.Kind, e.Function, e.Rule, e.Field, kind, fn, rule, field)
	}
}

func TestIsValidAcceptsPrintedCodesWithAnySeparators(t *testing.T) {
	t.Parallel()

	accepted := []string{"206-2", "2062", "20 62", "-2062-", " 1015 ", "2--062", "2062" + strings.Repeat(" ", 252)}
	for _, v := range accepted {
		if !legalnature.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
}

func TestIsValidRejectsOtherValues(t *testing.T) {
	t.Parallel()

	rejected := []string{
		"2063", "1014", "206", "20620", "206/2", "２０６２", "2062é", "20\n62", "", "2062" + strings.Repeat(" ", 253),
	}
	for _, v := range rejected {
		if legalnature.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestGetReturnsTheRecord(t *testing.T) {
	t.Parallel()

	got, ok := legalnature.Get("206-2")
	want := legalnature.Info{Code: "2062", Description: "Sociedade Empresária Limitada", Category: "2"}
	if !ok || got != want {
		t.Fatalf("Get(206-2) = %+v, %v; want %+v, true", got, ok, want)
	}
	if _, ok := legalnature.Get("2063"); ok {
		t.Fatal("Get(2063) found a row")
	}
}

func TestGetDescriptionReturnsTheName(t *testing.T) {
	t.Parallel()

	name, ok := legalnature.GetDescription("1015")
	if !ok || name != "Órgão Público do Poder Executivo Federal" {
		t.Fatalf("GetDescription(1015) = %q, %v", name, ok)
	}
	if name, ok := legalnature.GetDescription(""); ok || name != "" {
		t.Fatalf("GetDescription(\"\") = %q, %v; want none", name, ok)
	}
}

func TestFormatAndParse(t *testing.T) {
	t.Parallel()

	got, err := legalnature.Format(" 2 0 6 2 ")
	if err != nil || got != "206-2" {
		t.Fatalf("Format = %q, %v; want 206-2", got, err)
	}
	if _, err := legalnature.Format("206"); err == nil {
		t.Fatal("Format(206) gave no error")
	} else {
		wantError(t, err, brasilinterface.KindInvalidInput, "legalNature.format", ruleR8, "")
	}
}

func TestFormatShapeOnlyAndParse(t *testing.T) {
	t.Parallel()

	if got, err := legalnature.Format("1014"); err != nil || got != "101-4" {
		t.Fatalf("Format(1014) = %q, %v; want 101-4 (shape only)", got, err)
	}
	if got, err := legalnature.Parse("206-2"); err != nil || got != "2062" {
		t.Fatalf("Parse = %q, %v; want 2062", got, err)
	}
	if _, err := legalnature.Parse("206/2"); err == nil {
		t.Fatal("Parse(206/2) gave no error")
	} else {
		wantError(t, err, brasilinterface.KindInvalidInput, "legalNature.parse", ruleR8, "")
	}
}

func TestGenerateIsValid(t *testing.T) {
	t.Parallel()

	for range 50 {
		if g := legalnature.Generate(); !legalnature.IsValid(g) {
			t.Fatalf("Generate() = %q, not a valid code", g)
		}
	}
}

func TestListHasTheNinetyTwoCodesInOrder(t *testing.T) {
	t.Parallel()

	all := legalnature.List()
	if len(all) != 92 {
		t.Fatalf("List has %d codes, want 92", len(all))
	}
	for i := 1; i < len(all); i++ {
		if all[i-1].Code >= all[i].Code {
			t.Fatalf("List out of order at %s, %s", all[i-1].Code, all[i].Code)
		}
	}
}

func TestListByCategory(t *testing.T) {
	t.Parallel()

	got, err := legalnature.ListByCategory(" 5 ")
	if err != nil || len(got) != 3 || got[0].Code != "5010" || got[2].Code != "5037" {
		t.Fatalf("ListByCategory(5) = %+v, %v", got, err)
	}
	for _, bad := range []string{"6", "", "10", "01", "１"} {
		if _, err := legalnature.ListByCategory(bad); err == nil {
			t.Fatalf("ListByCategory(%q) gave no error", bad)
		} else {
			wantError(t, err, brasilinterface.KindInvalidArgument, "legalNature.listByCategory",
				"legalNature.R10", "category")
		}
	}
}
