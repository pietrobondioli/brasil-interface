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

// BusinessDayOption configures the business-day functions: the UF whose holidays also count (date.R17).
type BusinessDayOption func(*businessDayOptions)

type businessDayOptions struct {
	uf *string
}

// IsBusinessDayOption is the option type of IsBusinessDay.
type IsBusinessDayOption = BusinessDayOption

// AddBusinessDaysOption is the option type of AddBusinessDays.
type AddBusinessDaysOption = BusinessDayOption

// SubBusinessDaysOption is the option type of SubBusinessDays.
type SubBusinessDaysOption = BusinessDayOption

// DifferenceInBusinessDaysOption is the option type of DifferenceInBusinessDays.
type DifferenceInBusinessDaysOption = BusinessDayOption

func withUf(uf string) BusinessDayOption {
	return func(o *businessDayOptions) { o.uf = &uf }
}

// IsBusinessDayWithUf also counts the holidays of the UF (date.R6). Without it only the national ones count (R8).
func IsBusinessDayWithUf(uf string) BusinessDayOption { return withUf(uf) }

// AddBusinessDaysWithUf is IsBusinessDayWithUf for AddBusinessDays.
func AddBusinessDaysWithUf(uf string) BusinessDayOption { return withUf(uf) }

// SubBusinessDaysWithUf is IsBusinessDayWithUf for SubBusinessDays.
func SubBusinessDaysWithUf(uf string) BusinessDayOption { return withUf(uf) }

// DifferenceInBusinessDaysWithUf is IsBusinessDayWithUf for DifferenceInBusinessDays.
func DifferenceInBusinessDaysWithUf(uf string) BusinessDayOption { return withUf(uf) }

// firstDay and lastDay bound the dates (C-SIG-10): 0001-01-01 and 9999-12-31.
var (
	firstDay = calendar.Day(1, 1, 1)
	lastDay  = calendar.Day(9999, 12, 31)
)

// businessDays is the calendar of one scope (date.R17). Each year's holidays are read once (DEC-261).
type businessDays struct {
	rows  []*holidaysRow
	years map[int64]map[int64]bool
}

func newBusinessDays(rows []*holidaysRow) *businessDays {
	return &businessDays{rows: rows, years: map[int64]map[int64]bool{}}
}

// holidays is the set of holiday days of a year, read once per year.
func (c *businessDays) holidays(year int64) map[int64]bool {
	if h, ok := c.years[year]; ok {
		return h
	}
	h := map[int64]bool{}
	for _, r := range c.rows {
		if iso, ok := dateOf(r, year); ok {
			d, _ := calendar.Parse(iso)
			h[d] = true
		}
	}
	c.years[year] = h
	return h
}

// business reports Monday to Friday, and not a holiday of the scope.
func (c *businessDays) business(day int64) bool {
	if w := calendar.Weekday(day); w == 0 || w == 6 {
		return false
	}
	return !c.holidays(calendar.Year(day))[day]
}

// rangeMessage is the message of an out_of_range result (C-SIG-10).
const rangeMessage = "the result is outside 0001-01-01 to 9999-12-31"

// nthBusinessDay steps from day, by step, past n business days. False when the walk leaves the range.
func nthBusinessDay(cal *businessDays, day, n, step int64) (int64, bool) {
	cur := day
	for left := n; left > 0; {
		cur += step
		if cur < firstDay || cur > lastDay {
			return 0, false
		}
		if cal.business(cur) {
			left--
		}
	}
	return cur, true
}

// IsBusinessDay reports whether a date is a business day: Monday to Friday and not a holiday of the scope
// (date.R17). A date that does not exist is false (C-SIG-1, DEC-260). A UF on hold is unsupported (R7).
func IsBusinessDay(date string, opts ...BusinessDayOption) (bool, error) {
	o := norm.Options(opts)
	rows, err := holidayRows("date.isBusinessDay", o.uf)
	if err != nil {
		return false, err
	}
	day, ok := calendar.Parse(date)
	if !ok {
		return false, nil
	}
	return newBusinessDays(rows).business(day), nil
}

// walk moves n business days from a date: forward for step 1, back for step -1. The UF, then n, then the date
// are checked (C-SIG-12). Each business day is at least one day away, so more days than are left is out of range.
func walk(fn, rule, date string, n int64, opts []BusinessDayOption, step int64) (string, error) {
	o := norm.Options(opts)
	rows, err := holidayRows(fn, o.uf)
	if err != nil {
		return "", err
	}
	if n < 0 {
		return "", norm.Fail(brasilinterface.KindInvalidArgument, fn, "n", rule, "n must be a whole number, 0 or more")
	}
	day, ok := calendar.Parse(date)
	if !ok {
		return "", norm.Fail(brasilinterface.KindInvalidInput, fn, "", "date.R2", "the date is not a real day")
	}
	outOfRange := norm.Fail(brasilinterface.KindOutOfRange, fn, "", rule, rangeMessage)
	room := lastDay - day
	if step < 0 {
		room = day - firstDay
	}
	if n > room {
		return "", outOfRange
	}
	cur, ok := nthBusinessDay(newBusinessDays(rows), day, n, step)
	if !ok {
		return "", outOfRange
	}
	iso, _ := calendar.ISO(cur)
	return iso, nil
}

// AddBusinessDays returns the n-th business day after the date. n 0 returns the date unchanged (date.R18).
// n below 0 is invalid_argument, a bad date is invalid_input, and a result past 9999-12-31 is out_of_range.
func AddBusinessDays(date string, n int64, opts ...BusinessDayOption) (string, error) {
	return walk("date.addBusinessDays", "date.R18", date, n, opts, 1)
}

// SubBusinessDays returns the n-th business day before the date. n 0 returns the date unchanged (date.R19).
// A result before 0001-01-01 is out_of_range.
func SubBusinessDays(date string, n int64, opts ...BusinessDayOption) (string, error) {
	return walk("date.subBusinessDays", "date.R19", date, n, opts, -1)
}

// DifferenceInBusinessDays counts the business days after startDate up to and including endDate (date.R20). When
// endDate is before startDate the count is negative.
func DifferenceInBusinessDays(startDate, endDate string, opts ...BusinessDayOption) (int64, error) {
	const fn = "date.differenceInBusinessDays"
	o := norm.Options(opts)
	rows, err := holidayRows(fn, o.uf)
	if err != nil {
		return 0, err
	}
	start, okStart := calendar.Parse(startDate)
	end, okEnd := calendar.Parse(endDate)
	if !okStart || !okEnd {
		return 0, norm.Fail(brasilinterface.KindInvalidInput, fn, "", "date.R2", "a date is not a real day")
	}
	lo, hi, sign := start, end, int64(1)
	if start > end {
		lo, hi, sign = end, start, -1
	}
	calendarOf := newBusinessDays(rows)
	var count int64
	for day := lo + 1; day <= hi; day++ {
		if calendarOf.business(day) {
			count++
		}
	}
	return sign * count, nil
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
