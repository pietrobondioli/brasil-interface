package vin_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/vin"
)

func TestIsValidPermissiveDoesNotCheckPosition9(t *testing.T) {
	t.Parallel()
	valid := []string{
		"5GZCZ43D13S812715", "SGZCZ43D13S812715", "1M8GDM9AXKP042788", "1M8GDM9A0KP042788",
		"WP0ZZZ99ZTS392124", "KLATF08Y1VB363636", "1m8gdm9axkp042788", "1M8GDM9A XKP042788",
	}
	for _, v := range valid {
		if !vin.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
}

func TestIsValidStrictChecksPosition9(t *testing.T) {
	t.Parallel()
	strict := vin.WithMode(vin.ModeStrict)
	valid := []string{"5GZCZ43D13S812715", "1M8GDM9AXKP042788", "1m8gdm9axkp042788", "1M8GDM9A XKP042788"}
	for _, v := range valid {
		if !vin.IsValid(v, strict) {
			t.Errorf("IsValid(%q, strict) = false, want true", v)
		}
	}
	invalid := []string{"SGZCZ43D13S812715", "WP0ZZZ99ZTS392124", "KLATF08Y1VB363636", "1M8GDM9A0KP042788"}
	for _, v := range invalid {
		if vin.IsValid(v, strict) {
			t.Errorf("IsValid(%q, strict) = true, want false", v)
		}
	}
}

func TestIsValidRejectsBadValues(t *testing.T) {
	t.Parallel()
	invalid := []string{
		"", "1M8GDM9AXKP04278", "1M8GDM9AIKP042788", "1M8GDM9AOKP042788", "1M8GDM9AXUP042788",
		"1M8GDM9AX0P042788", "1M8GDM9AXZP042788", "1M8GDM9AXKP0427888", "1M8GDM9AXKP04278-",
	}
	for _, v := range invalid {
		if vin.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

// TestZeroModeIsPermissive checks that a zero Mode, which a program can build, is the default and not strict.
func TestZeroModeIsPermissive(t *testing.T) {
	t.Parallel()
	if !vin.IsValid("1M8GDM9A0KP042788", vin.WithMode(vin.Mode{})) {
		t.Fatal("zero Mode checks position 9, want permissive")
	}
}
