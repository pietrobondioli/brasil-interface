package eval

import "testing"

// A value that is not a whole number reads as -1, the marker no function takes (DEC-336).
func TestArgIntReadsANonWholeValueAsMinusOne(t *testing.T) {
	for _, v := range []any{1.5, "7", nil, true} {
		got, err := argInt([]any{v}, 0)
		if err != nil || got != -1 {
			t.Errorf("argInt(%v) = %d, %v; want -1, nil", v, got, err)
		}
	}
	got, err := argInt([]any{float64(7)}, 0)
	if err != nil || got != 7 {
		t.Errorf("argInt(7) = %d, %v; want 7, nil", got, err)
	}
}
