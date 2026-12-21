package cnpj_test

import (
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/cnpj"
)

func TestAlphanumeric(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"12.ABC.345/01DE-35", "12abc34501de35"} {
		if !cnpj.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	got, err := cnpj.Format("12abc34501de35")
	if err != nil || got != "12.ABC.345/01DE-35" {
		t.Fatalf("Format = %q, %v", got, err)
	}
	if cnpj.IsValid("12ABC34501DE36") {
		t.Error("IsValid with a wrong check digit = true")
	}
}

func TestGenerateIsValid(t *testing.T) {
	t.Parallel()
	for range 200 {
		if v := cnpj.Generate(); !cnpj.IsValid(v) {
			t.Fatalf("Generate() = %q is not valid", v)
		}
	}
}
