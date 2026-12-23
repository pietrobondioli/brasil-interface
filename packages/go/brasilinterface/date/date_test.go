package date_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/date"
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

func TestConvertToWordsWritesAnExistingDate(t *testing.T) {
	t.Parallel()
	got, err := date.ConvertToWords("2024-03-02")
	if err != nil || got != "dois de março de dois mil e vinte e quatro" {
		t.Fatalf("ConvertToWords = %q, %v; want the words, nil", got, err)
	}
	if _, err := date.ConvertToWords("2024-04-31"); err == nil {
		t.Fatal("ConvertToWords(2024-04-31) returned no error")
	}
}
