package check_test

import (
	"bytes"
	"errors"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
)

// failingReader is a random source that always fails.
type failingReader struct{}

func (failingReader) Read([]byte) (int, error) {
	return 0, errors.New("source failed")
}

func TestCharsPanicsWhenTheSourceFails(t *testing.T) {
	t.Parallel()
	defer func() {
		if recover() == nil {
			t.Fatal("Chars did not panic on a read error")
		}
	}()
	check.Chars(failingReader{}, 1, check.Decimal)
}

func TestCharsRejectsBytesAboveTheLastMultiple(t *testing.T) {
	t.Parallel()
	// 255 is at or above 250, the largest multiple of 10 below 256, so it is drawn again.
	if got := check.Chars(bytes.NewReader([]byte{255, 7}), 1, check.Decimal); got != "7" {
		t.Fatalf("Chars = %q, want %q", got, "7")
	}
}
