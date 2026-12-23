package iban_test

import (
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/iban"
)

const valid = "BR1800360305000010009795493C1"

func TestIsValidChecksTheCheckPairAndAcceptsAnyTypeAndHolder(t *testing.T) {
	t.Parallel()
	ok := []string{
		valid, "BR18 0036 0305 0000 1000 9795 493C 1", "br1800360305000010009795493c1",
		"BR4500360305000010009795493C0", "BR450036030500001000979549311",
	}
	for _, v := range ok {
		if !iban.IsValid(v) {
			t.Errorf("IsValid(%q) = false", v)
		}
	}
	bad := []string{
		"BR9800360305000010009795493C1", "BR0000360305000010009795493C1",
		"PT1800360305000010009795493C1", "BR180036030500001000979549", "",
	}
	for _, v := range bad {
		if iban.IsValid(v) {
			t.Errorf("IsValid(%q) = true", v)
		}
	}
}

func TestFormatAndParse(t *testing.T) {
	t.Parallel()
	if got, _ := iban.Format(valid); got != "BR18 0036 0305 0000 1000 9795 493C 1" {
		t.Errorf("Format = %q", got)
	}
	if got, _ := iban.Parse("BR18 0036 0305 0000 1000 9795 493C 1"); got != valid {
		t.Errorf("Parse = %q", got)
	}
}

func TestGetInfoReturnsTheParts(t *testing.T) {
	t.Parallel()
	got, err := iban.GetInfo("br1800360305000010009795493c1")
	want := iban.Info{Ispb: "00360305", Branch: "00001", Account: "0009795493", AccountType: "C", Holder: "1"}
	if err != nil || got != want {
		t.Fatalf("GetInfo = %+v, %v", got, err)
	}
}

func TestGetInfoNamesTheCheckOrTheShape(t *testing.T) {
	t.Parallel()
	checks := map[string]string{
		"BR0000360305000010009795493C1": "iban.R3",
		"BR9800360305000010009795493C1": "iban.R4",
	}
	for v, rule := range checks {
		_, err := iban.GetInfo(v)
		var lib *brasilinterface.Error
		if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidCheckDigit || lib.Rule != rule {
			t.Errorf("GetInfo(%q) = %v, want invalid_check_digit %s", v, err, rule)
		}
	}
	_, err := iban.GetInfo("PT1800360305000010009795493C1")
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) || lib.Kind != brasilinterface.KindInvalidInput || lib.Rule != "iban.R1" {
		t.Errorf("GetInfo(wrong country) = %v, want invalid_input iban.R1", err)
	}
}
