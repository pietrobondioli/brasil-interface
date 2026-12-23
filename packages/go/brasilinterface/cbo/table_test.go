package cbo

import "testing"

func TestTableHasEveryRowAndEachIsFound(t *testing.T) {
	t.Parallel()
	if len(cbo) != 2694 {
		t.Fatalf("table has %d rows, want 2694", len(cbo))
	}
	for _, r := range cbo {
		info, ok := Get(r.code)
		if !ok || info.Title != r.title || !IsValid(r.code) {
			t.Errorf("row %s: Get = %+v, %v", r.code, info, ok)
		}
	}
}
