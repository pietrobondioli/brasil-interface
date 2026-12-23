package brasilinterfaceapis_test

import (
	"errors"
	"testing"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
)

func TestIsIgnoresNilErrors(t *testing.T) {
	t.Parallel()
	var nilErr *apis.Error
	var err error = &apis.Error{Kind: apis.KindNotFound, Function: "ibge.getCnae"}
	if errors.Is(err, nilErr) {
		t.Fatal("errors.Is(err, typed nil) = true, want false")
	}
	if errors.Is(nilErr, apis.ErrNotFound) {
		t.Fatal("errors.Is(typed nil, ErrNotFound) = true, want false")
	}
}

func TestSentinelsMatchByKind(t *testing.T) {
	t.Parallel()
	var err error = &apis.Error{Kind: apis.KindRateLimited}
	if !errors.Is(err, apis.ErrRateLimited) || errors.Is(err, apis.ErrTimeout) {
		t.Fatal("errors.Is does not match by kind")
	}
}
