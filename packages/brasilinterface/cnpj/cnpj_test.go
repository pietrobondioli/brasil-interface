package cnpj

import "testing"

func TestAlphanumeric(t *testing.T) {
	for _, v := range []string{"12.ABC.345/01DE-35", "12abc34501de35"} {
		if !IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	got, err := Format("12abc34501de35")
	if err != nil || got != "12.ABC.345/01DE-35" {
		t.Fatalf("Format = %q, %v", got, err)
	}
	if IsValid("12ABC34501DE36") {
		t.Error("IsValid with a wrong check digit = true")
	}
}

func TestGenerateIsValid(t *testing.T) {
	for range 200 {
		if v := Generate(); !IsValid(v) {
			t.Fatalf("Generate() = %q is not valid", v)
		}
	}
}
