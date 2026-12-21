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
