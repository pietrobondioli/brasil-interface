package voterid

import (
	"errors"
	"testing"

	brasilinterface "github.com/pietrobondioli/brasil-interface/packages/go"
)

func TestIsValid(t *testing.T) {
	ok, err := IsValid("102345670388")
	if err != nil || !ok {
		t.Fatalf("IsValid = %v, %v; want true", ok, err)
	}
	ok, err = IsValid("102345670388", WithMode(ModeStrict))
	if err != nil || !ok {
		t.Fatalf("IsValid strict = %v, %v; want true", ok, err)
	}
	ok, err = IsValid("102345672984")
	if err != nil || ok {
		t.Fatalf("IsValid with UF 29 = %v, %v; want false", ok, err)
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

func TestUnknownModeIsInvalidArgument(t *testing.T) {
	_, err := IsValid("102345670388", WithMode(Mode(7)))
	if !errors.Is(err, brasilinterface.ErrInvalidArgument) {
		t.Fatalf("error = %v, want invalid_argument", err)
	}
}

func TestGenerateIsValidInEveryMode(t *testing.T) {
	for range 200 {
		v := Generate()
		for _, m := range []Mode{ModePermissive, ModeStrict} {
			if ok, err := IsValid(v, WithMode(m)); err != nil || !ok {
				t.Fatalf("Generate() = %q, IsValid mode %d = %v, %v", v, m, ok, err)
			}
		}
	}
}
