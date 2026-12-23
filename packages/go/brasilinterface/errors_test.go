package brasilinterface_test

import (
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
)

const fn = "cpf.format"

func TestSentinelsMatchByKind(t *testing.T) {
	t.Parallel()
	var err error = &brasilinterface.Error{
		Kind:     brasilinterface.KindInvalidInput,
		Function: fn,
		Message:  fn + ": bad",
	}
	if !errors.Is(err, brasilinterface.ErrInvalidInput) {
		t.Fatal("errors.Is(err, ErrInvalidInput) = false, want true")
	}
	if errors.Is(err, brasilinterface.ErrInvalidCheckDigit) {
		t.Fatal("errors.Is(err, ErrInvalidCheckDigit) = true, want false")
	}
	var lib *brasilinterface.Error
	if !errors.As(err, &lib) || lib.Function != fn {
		t.Fatalf("errors.As gave %+v", lib)
	}
}

func TestErrorReturnsTheMessage(t *testing.T) {
	t.Parallel()
	err := &brasilinterface.Error{
		Kind:     brasilinterface.KindUnsupported,
		Function: fn,
		Message:  fn + ": no",
	}
	if got := err.Error(); got != fn+": no" {
		t.Fatalf("Error() = %q, want the message", got)
	}
}

func TestIsIgnoresNilErrors(t *testing.T) {
	t.Parallel()
	var nilErr *brasilinterface.Error
	var err error = &brasilinterface.Error{Kind: brasilinterface.KindInvalidInput, Function: fn}
	if errors.Is(err, nilErr) {
		t.Fatal("errors.Is(err, typed nil) = true, want false")
	}
	if errors.Is(nilErr, brasilinterface.ErrInvalidInput) {
		t.Fatal("errors.Is(typed nil, ErrInvalidInput) = true, want false")
	}
}
