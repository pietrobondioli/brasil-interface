package date_test

import (
	"testing"

	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface/date"
)

func TestIsHolidayIsFalseForAShapeThatIsNotADate(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"abcd-ef-gh", "2026-02-30", "0000-01-01"} {
		got, err := date.IsHoliday(v)
		if err != nil || got {
			t.Fatalf("IsHoliday(%q) = %v, %v; want false, nil", v, got, err)
		}
	}
}

func TestASaturdayIsNotABusinessDayAndTheNextOneIsMonday(t *testing.T) {
	t.Parallel()
	got, err := date.IsBusinessDay("2026-12-26")
	if err != nil || got {
		t.Fatalf("IsBusinessDay(Saturday) = %v, %v; want false, nil", got, err)
	}
	next, err := date.AddBusinessDays("2026-12-26", 1)
	if err != nil || next != "2026-12-28" {
		t.Fatalf("AddBusinessDays(Saturday, 1) = %q, %v; want 2026-12-28, nil", next, err)
	}
}
