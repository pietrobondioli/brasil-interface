package voterid

import (
	"errors"
	"testing"

	brasilinterface "github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface"
)

func TestIsValid(t *testing.T) {
	if !IsValid("102345670388") {
		t.Fatal("IsValid(102345670388) = false, want true")
	}
	if !IsValid("102345670388", WithMode(ModeStrict)) {
		t.Fatal("IsValid strict = false, want true")
	}
	if IsValid("102345672984") {
		t.Fatal("IsValid with UF 29 = true, want false")
	}
}

func TestGetInfo(t *testing.T) {
	info, err := GetInfo("102345670388")
	if err != nil || info.UF != "RJ" {
		t.Fatalf("GetInfo = %+v, %v; want UF RJ", info, err)
	}
	if _, err := GetInfo("102345670389"); !errors.Is(err, brasilinterface.ErrInvalidCheckDigit) {
		t.Fatalf("GetInfo(bad check digit) error = %v, want invalid_check_digit", err)
	}
}

func TestGenerateIsValidInEveryMode(t *testing.T) {
	for range 200 {
		v := Generate()
		for _, m := range []Mode{ModePermissive, ModeStrict} {
			if !IsValid(v, WithMode(m)) {
				t.Fatalf("Generate() = %q is not valid in mode %v", v, m)
			}
		}
	}
}
