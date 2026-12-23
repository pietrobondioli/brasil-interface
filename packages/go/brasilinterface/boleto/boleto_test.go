package boleto_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/boleto"
)

// TestGenerateIsValidAndGetInfoAccepts checks that every draw, plain or formatted, passes IsValid and that
// GetInfo does not refuse it (boleto.R17, R20, R26).
func TestGenerateIsValidAndGetInfoAccepts(t *testing.T) {
	t.Parallel()
	for range 200 {
		checkGenerated(t, boleto.Generate())
		checkGenerated(t, boleto.Generate(boleto.WithFormatted(true)))
	}
}

func checkGenerated(t *testing.T, v string) {
	t.Helper()
	if !boleto.IsValid(v) {
		t.Fatalf("Generate() = %q is not valid", v)
	}
	if _, err := boleto.GetInfo(v); err != nil {
		t.Fatalf("GetInfo(%q) refused a generated value: %v", v, err)
	}
}
