package cstibscbs_test

import (
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cstibscbs"
)

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"830", " 410 ", "4 10"} {
		if !cstibscbs.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{"001", "00", "0000", "41O", "", "   ", strings.Repeat("4", 257)} {
		if cstibscbs.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestGetFound(t *testing.T) {
	t.Parallel()
	want := cstibscbs.Info{Code: "410", Description: "Imunidade e não incidência", ValidFrom: "2025-05-01"}
	got, ok := cstibscbs.Get("410")
	if !ok || got != want {
		t.Fatalf("Get(410) = %+v, %v, want %+v, true", got, ok, want)
	}
	got, ok = cstibscbs.Get("550")
	if !ok || got.Description != "Suspensão" {
		t.Fatalf("Get(550) = %+v, %v, want description Suspensão", got, ok)
	}
}

func TestGetNotFound(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"001", "41O", "", strings.Repeat("4", 257)} {
		if _, ok := cstibscbs.Get(v); ok {
			t.Errorf("Get(%q) found, want none", v)
		}
	}
}
