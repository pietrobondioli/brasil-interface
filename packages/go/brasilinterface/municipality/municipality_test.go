package municipality_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/municipality"
)

func TestGetByCodeIsNoneForAKeyOverTheCap(t *testing.T) {
	t.Parallel()
	if _, ok := municipality.GetByCode(strings.Repeat("1", 257)); ok {
		t.Fatal("GetByCode of a 257-character key found a row")
	}
}

func TestList(t *testing.T) {
	t.Parallel()
	all := municipality.List()
	if len(all) != 5571 {
		t.Fatalf("List has %d rows, want 5571", len(all))
	}
	first := municipality.Info{Code: "1100015", Name: "Alta Floresta D'Oeste", Uf: "RO"}
	last := municipality.Info{Code: "5300108", Name: "Brasília", Uf: "DF"}
	if all[0] != first || all[len(all)-1] != last {
		t.Fatalf("List first and last = %+v, %+v; want %+v, %+v", all[0], all[len(all)-1], first, last)
	}
}

func TestListByAreaCode(t *testing.T) {
	t.Parallel()
	got, err := municipality.ListByAreaCode(" 61 ")
	if err != nil || len(got) == 0 {
		t.Fatalf("ListByAreaCode(\" 61 \") = %d rows, %v; want the DF and GO municipalities", len(got), err)
	}
	for _, m := range got {
		if m.Uf != "DF" && m.Uf != "GO" {
			t.Fatalf("ListByAreaCode(61) has %+v, want only DF and GO", m)
		}
	}
}

// TestListByAreaCodeRejects covers a value that is not 2 digits (a space is not removed here), and a 2-digit value
// that is no DDD: both are invalid_input for municipality.R11.
func TestListByAreaCodeRejects(t *testing.T) {
	t.Parallel()
	for _, in := range []string{"1", "6 1", "10"} {
		_, err := municipality.ListByAreaCode(in)
		var e *brasilinterface.Error
		if !errors.As(err, &e) || e.Kind != brasilinterface.KindInvalidInput || e.Rule != "municipality.R11" {
			t.Errorf("ListByAreaCode(%q) error = %v, want invalid_input with rule municipality.R11", in, err)
		}
	}
}
