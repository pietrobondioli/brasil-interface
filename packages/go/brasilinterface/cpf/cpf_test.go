package cpf

import (
	"errors"
	"testing"

	brasilinterface "github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
)

func TestIsValid(t *testing.T) {
	for _, v := range []string{"529.982.247-25", " 52998224725 ", "111.444.777-35"} {
		if !IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{"", "52998224726", "00000000000", "5299822472X", "５２９９８２２４７２５"} {
		if IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestFormat(t *testing.T) {
	got, err := Format("52998224725")
	if err != nil || got != "529.982.247-25" {
		t.Fatalf("Format = %q, %v", got, err)
	}
	got, err = Format("52998224725", WithObfuscate(true))
	if err != nil || got != "***.982.247-**" {
		t.Fatalf("Format obfuscated = %q, %v", got, err)
	}
	if _, err := Format("123"); !errors.Is(err, brasilinterface.ErrInvalidInput) {
		t.Fatalf("Format(short) error = %v, want invalid_input", err)
	}
}

func TestGetInfo(t *testing.T) {
	info, err := GetInfo("123.456.781-43")
	if err != nil || info.FiscalRegion != "1" || len(info.States) != 5 {
		t.Fatalf("GetInfo(region 1) = %+v, %v", info, err)
	}
	info, err = GetInfo("529.982.247-25")
	if err != nil || info.FiscalRegion != "7" || len(info.States) != 0 {
		t.Fatalf("GetInfo(region 7) = %+v, %v; want no states (DEC-76)", info, err)
	}
	if _, err := GetInfo("52998224726"); !errors.Is(err, brasilinterface.ErrInvalidCheckDigit) {
		t.Fatalf("GetInfo(bad check digit) error = %v, want invalid_check_digit", err)
	}
}

func TestGenerateIsValid(t *testing.T) {
	for range 200 {
		if v := Generate(); !IsValid(v) {
			t.Fatalf("Generate() = %q is not valid", v)
		}
	}
	if v := Generate(WithFormatted(true)); len(v) != 14 || !IsValid(v) {
		t.Fatalf("Generate(WithFormatted) = %q", v)
	}
}
