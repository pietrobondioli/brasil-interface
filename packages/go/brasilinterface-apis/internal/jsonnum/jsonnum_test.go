package jsonnum_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/jsonnum"
)

func TestShort(t *testing.T) {
	t.Parallel()
	for raw, want := range map[string]string{"13.50": "13.5", "13.0": "13", "13": "13", "-0.25": "-0.25"} {
		got, ok := jsonnum.Short([]byte(raw))
		if !ok || got != want {
			t.Errorf("Short(%s) = %q, %v; want %q", raw, got, ok, want)
		}
	}
	for _, raw := range []string{"1e3", "1.5E+2", "\"13\"", "null", ""} {
		if _, ok := jsonnum.Short([]byte(raw)); ok {
			t.Errorf("Short(%s) accepted", raw)
		}
	}
}

func TestCount(t *testing.T) {
	t.Parallel()
	for raw, want := range map[string]int64{"0": 0, "118": 118, "118.0": 118, "9007199254740991": 9007199254740991} {
		got, ok := jsonnum.Count([]byte(raw))
		if !ok || got != want {
			t.Errorf("Count(%s) = %d, %v; want %d", raw, got, ok, want)
		}
	}
	for _, raw := range []string{"9007199254740992", "118.5", "-1", "1e2", "99999999999999999999"} {
		if _, ok := jsonnum.Count([]byte(raw)); ok {
			t.Errorf("Count(%s) accepted", raw)
		}
	}
}
