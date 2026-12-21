// Package calendar counts calendar days as whole numbers: days since 1970-01-01, proleptic Gregorian, with no
// time or time zone. It reads and writes the two date forms the APIs use: yyyy-mm-dd and dd/mm/yyyy.
package calendar

import "fmt"

// Day returns the days from 1970-01-01 to a date. Years count from March, so a leap day ends its year.
func Day(year, month, day int64) int64 {
	y := year
	if month <= 2 {
		y--
	}
	before := (153*mod(month+9, 12) + 2) / 5
	return 365*y + div(y, 4) - div(y, 100) + div(y, 400) + before + day - 719469
}

// Civil returns the year, month and day of a day.
func Civil(n int64) (year, month, day int64) {
	z := n + 719468
	era := div(z, 146097)
	ofEra := mod(z, 146097)
	yearOfEra := (ofEra - ofEra/1460 + ofEra/36524 - ofEra/146096) / 365
	ofYear := ofEra - (365*yearOfEra + yearOfEra/4 - yearOfEra/100)
	m := (5*ofYear + 2) / 153
	month = m - 9
	if m < 10 {
		month = m + 3
	}
	year = yearOfEra + era*400
	if month <= 2 {
		year++
	}
	day = ofYear - (153*m+2)/5 + 1
	return year, month, day
}

// ISO is a day as yyyy-mm-dd. The caller has checked that the day is in years 1 to 9999.
func ISO(n int64) string {
	y, m, d := Civil(n)
	return fmt.Sprintf("%04d-%02d-%02d", y, m, d)
}

// Brazilian is a day as dd/mm/yyyy, the form the Banco Central reads (bcbSgs.R4).
func Brazilian(n int64) string {
	y, m, d := Civil(n)
	return fmt.Sprintf("%02d/%02d/%04d", d, m, y)
}

// ParseISO returns the day of a yyyy-mm-dd date, or false when v is not one or the date does not exist.
func ParseISO(v string) (int64, bool) {
	if len(v) != 10 || v[4] != '-' || v[7] != '-' {
		return 0, false
	}
	return parse(v, digitsAt(v, 0, 4), digitsAt(v, 5, 7), digitsAt(v, 8, 10), ISO)
}

// ParseBrazilian returns the day of a dd/mm/yyyy date, or false when v is not one or the date does not exist.
func ParseBrazilian(v string) (int64, bool) {
	if len(v) != 10 || v[2] != '/' || v[5] != '/' {
		return 0, false
	}
	return parse(v, digitsAt(v, 6, 10), digitsAt(v, 3, 5), digitsAt(v, 0, 2), Brazilian)
}

// digitsAt is the number in v[from:to], or -1 when it is not all ASCII digits.
func digitsAt(v string, from, to int) int64 {
	var n int64
	for i := from; i < to; i++ {
		if v[i] < '0' || v[i] > '9' {
			return -1
		}
		n = n*10 + int64(v[i]-'0')
	}
	return n
}

// parse builds the day from its parts. It is a day only when it is in years 1 to 9999, a real date, and prints
// back as v: written in full, with every digit.
func parse(v string, year, month, day int64, format func(int64) string) (int64, bool) {
	if year < 0 || month < 0 || day < 0 {
		return 0, false
	}
	n := Day(year, month, day)
	if y, _, _ := Civil(n); y < 1 || y > 9999 || format(n) != v {
		return 0, false
	}
	return n, true
}

// div is floor division for a positive b, so negative days behave.
func div(a, b int64) int64 {
	q := a / b
	if a%b < 0 {
		q--
	}
	return q
}

// mod is the non-negative remainder for a positive b.
func mod(a, b int64) int64 {
	r := a % b
	if r < 0 {
		r += b
	}
	return r
}
