package legalnature

import (
	"errors"
	"testing"
)

type failingReader struct{}

func (failingReader) Read([]byte) (int, error) { return 0, errors.New("no entropy") }

// A broken random source is a broken build, so generateWith panics rather than return a fake code.
func TestGenerateWithPanicsWhenTheSourceFails(t *testing.T) {
	t.Parallel()

	defer func() {
		if recover() == nil {
			t.Fatal("generateWith did not panic on a failing source")
		}
	}()
	generateWith(failingReader{})
}
