package eval_test

import "testing"

// TestMunicipalityListThroughTheRegistry runs municipality.list through the registry. No shared case calls it, so
// this is the only test that reaches its entry: 5,571 rows.
func TestMunicipalityListThroughTheRegistry(t *testing.T) {
	t.Parallel()
	resp := serve(t, map[string]any{"fn": "municipality.list", "args": []any{}})
	rows, ok := resp["returns"].([]any)
	if !ok || len(rows) != 5571 {
		t.Fatalf("municipality.list = %v, want 5571 rows", resp)
	}
}
