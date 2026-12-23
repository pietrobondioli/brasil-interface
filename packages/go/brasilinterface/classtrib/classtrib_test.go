package classtrib_test

import (
	"strings"
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/classtrib"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"000001", " 410999 ", "41 0999", "000006"} {
		if !classtrib.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"000007", "999999", "000-001", "000.001", "00001", "0000é1", "", "   ", strings.Repeat("0", 257),
	} {
		if classtrib.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestGetFound(t *testing.T) {
	t.Parallel()
	want := classtrib.Info{Code: "550029", Description: "Zona de Processamento de Exportação", CST: "550"}
	got, ok := classtrib.Get("550029")
	if !ok || got != want {
		t.Fatalf("Get(550029) = %+v, %v, want %+v, true", got, ok, want)
	}
	got, ok = classtrib.Get("41 0999")
	if !ok || got.Code != "410999" || got.CST != "410" {
		t.Fatalf("Get(41 0999) = %+v, %v, want code 410999 and cst 410", got, ok)
	}
}

func TestGetNotFound(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"000007", "000-001", "", strings.Repeat("0", 257)} {
		if _, ok := classtrib.Get(v); ok {
			t.Errorf("Get(%q) found, want none", v)
		}
	}
}
