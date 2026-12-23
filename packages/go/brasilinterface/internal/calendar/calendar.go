// Package calendar counts calendar days as whole numbers: days since 1970-01-01, proleptic Gregorian, with no
// time or time zone (C-SIG-10).
package calendar

import (
	"fmt"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// Day returns the days from 1970-01-01 to a date. Years count from March, so a leap day ends its year.
func Day(year, month, day int64) int64 {
	y := year
	if month <= 2 {
		y--
	}
	before := (153*mod(month+9, 12) + 2) / 5
	return 365*y + div(y, 4) - div(y, 100) + div(y, 400) + before + day - 719469
}

// ISO is the ISO date of a day, or false outside years 0001 to 9999.
func ISO(n int64) (string, bool) {
	y, m, d := civil(n)
	if y < 1 || y > 9999 {
		return "", false
	}
	return fmt.Sprintf("%04d-%02d-%02d", y, m, d), true
}

// Parse returns the day of an ISO date, or false when v is not one or the date does not exist.
func Parse(v string) (int64, bool) {
	if len(v) != 10 || v[4] != '-' || v[7] != '-' {
		return 0, false
	}
	if !norm.Digits(v[:4]) || !norm.Digits(v[5:7]) || !norm.Digits(v[8:]) {
		return 0, false
	}
	n := Day(atoi(v[:4]), atoi(v[5:7]), atoi(v[8:]))
	if iso, ok := ISO(n); !ok || iso != v {
		return 0, false
	}
	return n, true
}

// Year returns the year of a day.
func Year(n int64) int64 {
	y, _, _ := civil(n)
	return y
}

// Weekday returns 0 for Sunday to 6 for Saturday.
func Weekday(n int64) int64 {
	return mod(n+4, 7)
}

// civil returns the year, month and day of a day.
func civil(n int64) (year, month, day int64) {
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

// div is floor division for a positive b, so negative days behave (Rust div_euclid).
func div(a, b int64) int64 {
	q := a / b
	if a%b < 0 {
		q--
	}
	return q
}

// mod is the non-negative remainder for a positive b (Rust rem_euclid).
func mod(a, b int64) int64 {
	r := a % b
	if r < 0 {
		r += b
	}
	return r
}

// atoi reads digits only, checked by the caller.
func atoi(s string) int64 {
	var n int64
	for i := range len(s) {
		n = n*10 + int64(s[i]-'0')
	}
	return n
}
