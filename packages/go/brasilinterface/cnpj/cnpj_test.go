package cnpj_test

import (
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cnpj"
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

func TestGetInfoSplitsRootBranchAndCheckDigits(t *testing.T) {
	t.Parallel()
	info, err := cnpj.GetInfo("12.ABC.345/01DE-35")
	if err != nil || info != (cnpj.Info{Root: "12ABC345", Branch: "01DE", CheckDigits: "35"}) {
		t.Fatalf("GetInfo = %+v, %v", info, err)
	}
	info, err = cnpj.GetInfo("11222333000181")
	if err != nil || info != (cnpj.Info{Root: "11222333", Branch: "0001", CheckDigits: "81"}) {
		t.Fatalf("GetInfo(numeric) = %+v, %v", info, err)
	}
}

func TestGetInfoNamesTheWrongCheckDigit(t *testing.T) {
	t.Parallel()
	for _, tc := range []struct{ value, rule string }{
		{"12ABC34501DE25", "cnpj.R5"},
		{"12ABC34501DE36", "cnpj.R6"},
	} {
		_, err := cnpj.GetInfo(tc.value)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidCheckDigit || lib.Rule != tc.rule {
			t.Errorf("GetInfo(%q) error = %v, want invalid_check_digit %s", tc.value, err, tc.rule)
		}
	}
}

func TestGetInfoShapeErrorIsInvalidInput(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"", "12ABC34501DE3", "12ABC34501DE35X"} {
		if _, err := cnpj.GetInfo(v); !errors.Is(err, brasilinterface.ErrInvalidInput) {
			t.Errorf("GetInfo(%q) error = %v, want invalid_input", v, err)
		}
	}
}
