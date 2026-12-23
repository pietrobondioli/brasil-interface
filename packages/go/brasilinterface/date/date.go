// Package date tells whether a day is a national or state holiday, and lists the holidays of a year
// (date.R1 to R16). Dates are ISO strings (C-SIG-10).
package date

import (
	"cmp"
	"slices"
	"strconv"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/calendar"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/number"
)

// Holiday is one holiday of a year: its ISO date, its name in Portuguese, and its scope, BR for a national
// holiday or the UF.
type Holiday struct {
	Date  string `json:"date"`
	Name  string `json:"name"`
	Scope string `json:"scope"`
}

// IsHolidayOption configures IsHoliday.
type IsHolidayOption func(*isHolidayOptions)

type isHolidayOptions struct {
	uf *string
}

// IsHolidayWithUf also counts the holidays of the UF (date.R6). Without it only the national ones count (R8).
func IsHolidayWithUf(uf string) IsHolidayOption {
	return func(o *isHolidayOptions) { o.uf = &uf }
}

// GetHolidaysOption configures GetHolidays.
type GetHolidaysOption func(*getHolidaysOptions)

type getHolidaysOptions struct {
	uf *string
}

// GetHolidaysWithUf also lists the holidays of the UF (date.R15). Without it only the national ones are listed.
func GetHolidaysWithUf(uf string) GetHolidaysOption {
	return func(o *getHolidaysOptions) { o.uf = &uf }
}

// IsHoliday reports whether a date is a holiday: national, or of the UF given (date.R3 to R6). A date that does
// not exist is false. A UF whose holidays are on hold is unsupported for every date (R7).
func IsHoliday(date string, opts ...IsHolidayOption) (bool, error) {
	o := norm.Options(opts)
	rows, err := holidayRows("date.isHoliday", o.uf)
	if err != nil {
		return false, err
	}
	day, ok := calendar.Parse(date)
	if !ok {
		return false, nil
	}
	year := calendar.Year(day)
	for _, r := range rows {
		if d, ok := dateOf(r, year); ok && d == date {
			return true, nil
		}
	}
	return false, nil
}

// GetHolidays lists the holidays of a year, national and of the UF given, by date then scope (date.R15). A year
// outside 1 to 9999 is invalid_argument, checked after the UF (R16, C-SIG-12). An empty list means none.
func GetHolidays(year int64, opts ...GetHolidaysOption) ([]Holiday, error) {
	o := norm.Options(opts)
	const fn = "date.getHolidays"
	rows, err := holidayRows(fn, o.uf)
	if err != nil {
		return nil, err
	}
	if year < 1 || year > 9999 {
		return nil, norm.Fail(brasilinterface.KindInvalidArgument, fn, "year", "date.R16", "year must be 1 to 9999")
	}
	out := []Holiday{}
	for _, r := range rows {
		if d, ok := dateOf(r, year); ok {
			out = append(out, Holiday{Date: d, Name: r.name, Scope: r.uf})
		}
	}
	slices.SortFunc(out, func(a, b Holiday) int {
		return cmp.Or(
			strings.Compare(a.Date, b.Date), strings.Compare(a.Scope, b.Scope), strings.Compare(a.Name, b.Name),
		)
	})
	return out, nil
}

// holidayRows returns the holiday rows of the country and of the UF (date.R7). A UF is checked first. If a row
// of that scope is on hold, the call is unsupported.
func holidayRows(fn string, uf *string) ([]*holidaysRow, error) {
	scope, err := scopeOf(fn, uf)
	if err != nil {
		return nil, err
	}
	var out []*holidaysRow
	for _, r := range rowsIn(scope) {
		switch r.answer {
		case answerUnsupported:
			return nil, norm.Fail(
				brasilinterface.KindUnsupported, fn, "", "date.R7", "the holidays of this UF are on hold",
			)
		case answerHoliday:
			out = append(out, r)
		default: // not_holiday rows change nothing (R14)
		}
	}
	return out, nil
}

// rowsIn returns the rows of a scope, the country's rows included.
func rowsIn(scope string) []*holidaysRow {
	var out []*holidaysRow
	for i := range holidays {
		if r := &holidays[i]; inScope(r, scope) {
			out = append(out, r)
		}
	}
	return out
}

// inScope reports whether a row counts for a scope: the country's rows always do (R6).
func inScope(r *holidaysRow, scope string) bool {
	return r.uf == "BR" || r.uf == scope
}

// scopeOf is the scope of a call: the UF when it is given, else the country (R6, R8).
func scopeOf(fn string, uf *string) (string, error) {
	if uf == nil {
		return "BR", nil
	}
	return norm.UF(fn, *uf)
}

// answerHoliday and answerUnsupported are the answers of a holiday row (R9, R14). not_holiday changes nothing.
const (
	answerHoliday     = "holiday"
	answerUnsupported = "unsupported"
)

// dateOf is the date a row gives in a year, or false when the row's law is not in force on that day (R14).
// ISO dates compare as text.
func dateOf(r *holidaysRow, year int64) (string, bool) {
	iso, ok := calendar.ISO(dayOfRule(r.rule, year))
	if !ok || (r.validFrom != "" && iso < r.validFrom) || (r.validUntil != "" && iso > r.validUntil) {
		return "", false
	}
	return iso, true
}

// dayOfRule is the day a rule gives in a year: MM-DD, easter+n, easter-n, or date.R13 (SC: 25 November moves
// to the next Sunday when it falls Monday to Friday).
func dayOfRule(rule string, year int64) int64 {
	if off, ok := strings.CutPrefix(rule, "easter"); ok {
		n, _ := strconv.Atoi(off)
		return easter(year) + int64(n)
	}
	if rule == "date.R13" {
		d := calendar.Day(year, 11, 25)
		if w := calendar.Weekday(d); w != 0 && w != 6 {
			d += 7 - w
		}
		return d
	}
	month, day, _ := strings.Cut(rule, "-")
	m, _ := strconv.Atoi(month)
	d, _ := strconv.Atoi(day)
	return calendar.Day(year, int64(m), int64(d))
}

// easter is the day of Easter Sunday of a year (date.R11, Meeus, Jones and Butcher).
func easter(year int64) int64 {
	golden, century, rest := year%19, year/100, year%100
	moonShift := (century - (century+8)/25 + 1) / 3
	epact := (19*golden + century - century/4 - moonShift + 15) % 30
	toSunday := (32 + 2*(century%4) + 2*(rest/4) - epact - rest%4) % 7
	late := (golden + 11*epact + 22*toSunday) / 451
	n := epact + toSunday - 7*late + 114
	return calendar.Day(year, n/31, n%31+1)
}

var months = [12]string{
	"janeiro", "fevereiro", "março", "abril", "maio", "junho",
	"julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
}

// ConvertToWords writes an ISO date out in words, in lower case: 2024-03-02 is "dois de março de dois mil e vinte e
// quatro" (date.R22). A value that is not an existing ISO date is invalid_input (date.R21).
func ConvertToWords(value string) (string, error) {
	const fn = "date.convertToWords"
	if _, ok := calendar.Parse(value); !ok {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "date.R21", "value is not an ISO date")
	}
	// The parts are digits of a checked date, so number.ConvertToWords cannot fail on them.
	dayNumber, _ := strconv.Atoi(value[8:])
	day := "primeiro"
	if dayNumber != 1 {
		day, _ = number.ConvertToWords(value[8:])
	}
	monthNumber, _ := strconv.Atoi(value[5:7])
	year, _ := number.ConvertToWords(value[:4])
	return day + " de " + months[monthNumber-1] + " de " + year, nil
}
