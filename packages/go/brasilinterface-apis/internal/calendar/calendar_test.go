package calendar_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/internal/calendar"
)

func TestDayAndCivilAreInverse(t *testing.T) {
	t.Parallel()
	if calendar.Day(1970, 1, 1) != 0 {
		t.Fatal("1970-01-01 is not day 0")
	}
	for n := calendar.Day(1, 1, 1); n <= calendar.Day(9999, 12, 31); n++ {
		y, m, d := calendar.Civil(n)
		if calendar.Day(y, m, d) != n {
			t.Fatalf("day %d is %04d-%02d-%02d, which is day %d", n, y, m, d, calendar.Day(y, m, d))
		}
	}
}

func TestPrintedForms(t *testing.T) {
	t.Parallel()
	n := calendar.Day(2024, 2, 29)
	if got := calendar.ISO(n); got != "2024-02-29" {
		t.Errorf("ISO = %s", got)
	}
	if got := calendar.Brazilian(n); got != "29/02/2024" {
		t.Errorf("Brazilian = %s", got)
	}
}

func TestParseISO(t *testing.T) {
	t.Parallel()
	if n, ok := calendar.ParseISO("2024-02-29"); !ok || n != calendar.Day(2024, 2, 29) {
		t.Errorf("ParseISO(2024-02-29) = %d, %v", n, ok)
	}
	for _, bad := range []string{
		"", "2024-1-01", "2024/01/01", "2024-02-30", "2024-13-01", "20a4-01-01",
		"0000-01-01", "9999-12-32", "-024-01-01", "2024-01-0x",
	} {
		if _, ok := calendar.ParseISO(bad); ok {
			t.Errorf("ParseISO(%q) accepted", bad)
		}
	}
}

func TestParseBrazilian(t *testing.T) {
	t.Parallel()
	if n, ok := calendar.ParseBrazilian("01/03/2022"); !ok || n != calendar.Day(2022, 3, 1) {
		t.Errorf("ParseBrazilian(01/03/2022) = %d, %v", n, ok)
	}
	for _, bad := range []string{"", "1/3/2022", "2022-03-01", "31/02/2024", "01-03-2022", "0a/03/2022", "01/03/0000"} {
		if _, ok := calendar.ParseBrazilian(bad); ok {
			t.Errorf("ParseBrazilian(%q) accepted", bad)
		}
	}
}
