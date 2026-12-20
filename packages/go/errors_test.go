package brasilinterface

import (
	"errors"
	"testing"
)

func TestSentinelsMatchByKind(t *testing.T) {
	var err error = &Error{Kind: KindInvalidInput, Function: "cpf.format", Message: "cpf.format: bad"}
	if !errors.Is(err, ErrInvalidInput) {
		t.Fatal("errors.Is(err, ErrInvalidInput) = false, want true")
	}
	if errors.Is(err, ErrInvalidCheckDigit) {
		t.Fatal("errors.Is(err, ErrInvalidCheckDigit) = true, want false")
	}
	var lib *Error
	if !errors.As(err, &lib) || lib.Function != "cpf.format" {
		t.Fatalf("errors.As gave %+v", lib)
	}
}
