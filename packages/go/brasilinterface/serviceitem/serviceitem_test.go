package serviceitem_test

import (
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/serviceitem"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"1.01", "40.01", "1.03", " 1.02 ", "1. 02"} {
		if !serviceitem.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"3.01", "01.01", "41.01", "1.1", "1.0100", "1-01", "1.0a", "１.０１", "1.01.", "",
		"1.01" + strings.Repeat(" ", 253),
	} {
		if serviceitem.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestGetFound(t *testing.T) {
	t.Parallel()
	want := serviceitem.Info{Code: "1.01", Description: "Análise e desenvolvimento de sistemas."}
	if got, ok := serviceitem.Get("1.01"); !ok || got != want {
		t.Errorf("Get(1.01) = %+v, %v, want %+v, true", got, ok, want)
	}
	if got, ok := serviceitem.Get(" 1.02 "); !ok || got.Description != "Programação." {
		t.Errorf("Get( 1.02 ) = %+v, %v, want Programação.", got, ok)
	}
	if got, ok := serviceitem.Get("1.03"); !ok || !strings.HasPrefix(got.Description, "Processamento, armazenamento") {
		t.Errorf("Get(1.03) = %+v, %v, want the wording in force", got, ok)
	}
}

func TestGetNone(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"3.01", "01.01", "41.01", "", "1.0100"} {
		if got, ok := serviceitem.Get(v); ok {
			t.Errorf("Get(%q) = %+v, true, want none", v, got)
		}
	}
}
