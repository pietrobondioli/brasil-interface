// Package boleto reads boletos, the payment slips of Brazil: the bancário barcode and payment line (44 and 47
// digits), and the arrecadação barcode and payment line (44 and 48 digits) (boleto.R1 to R23).
package boleto

import (
	"crypto/rand"
	"strconv"
	"strings"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/calendar"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/check"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const (
	barcodeLen  = 44
	bankLineLen = 47
	slipLineLen = 48
	// cycle is the days until a due-date factor repeats (boleto.R13).
	cycle = 9000
	// bankFirst is the first digit of a bancario barcode: not 8, which starts an arrecadacao (boleto.R26), and
	// not 9, so the bank is never 988, which GetInfo refuses (boleto.R17).
	bankFirst = "01234567"
)

var (
	// shape is a barcode or a payment line; separators are removed first (boleto.R2).
	shape = &norm.Shape{
		Separators: " .-",
		Alphabet:   check.Decimal,
		Lengths:    []int{barcodeLen, bankLineLen, slipLineLen},
		Rule:       "boleto.R1",
	}
	// barcodeShape is a barcode only (boleto.R15).
	barcodeShape = &norm.Shape{
		Separators: " .-",
		Alphabet:   check.Decimal,
		Lengths:    []int{barcodeLen},
		Rule:       "boleto.R15",
	}
	// base is factor 0 (boleto.R13), and restart the day the factor went back to 1000 (boleto.R19).
	base    = calendar.Day(1997, 10, 7)
	restart = calendar.Day(2025, 2, 22)
)

// GetInfoOption configures GetInfo.
type GetInfoOption func(*getInfoOptions)

type getInfoOptions struct {
	asOf *string
}

// WithAsOf sets an ISO date near the due date, such as the day the boleto was issued. The factor repeats every
// 9000 days, and asOf says which cycle the due date is in (boleto.R19).
func WithAsOf(asOf string) GetInfoOption {
	return func(o *getInfoOptions) { o.asOf = &asOf }
}

// Info is the fields of a boleto. Which ones are set depends on Type: a bancário has the bank fields, an
// arrecadação has the segment and value fields.
type Info struct {
	Type      string  `json:"type"`
	BankCode  *string `json:"bankCode"`
	Currency  *string `json:"currency"`
	DueDate   *string `json:"dueDate"`
	Amount    *string `json:"amount"`
	FreeField string  `json:"freeField"`
	Segment   *string `json:"segment"`
	ValueType *string `json:"valueType"`
	Reference *string `json:"reference"`
	CompanyId *string `json:"companyId"`
}

// GenerateOption configures Generate.
type GenerateOption func(*generateOptions)

type generateOptions struct {
	formatted bool
}

// WithFormatted returns the digitable line (47 digits, masked) instead of the 44-digit barcode (boleto.R25).
func WithFormatted(on bool) GenerateOption {
	return func(o *generateOptions) { o.formatted = on }
}

// IsValid reports whether value is a barcode or a payment line with valid check digits. It never fails.
func IsValid(value string) bool {
	_, dvOK, err := read("boleto.isValid", value)
	return err == nil && dvOK
}

// Parse returns the 44 digits of a barcode. A payment line is invalid_input, and no check digit is checked
// (boleto.R15).
func Parse(value string) (string, error) {
	return norm.Require("boleto.parse", value, barcodeShape)
}

// GetInfo returns the fields of a valid boleto. The due date is the one from 2025-02-22 on, or the one nearest
// asOf (boleto.R13, R19). A factor of 0000 has no due date (R18). Bank 988 is unsupported (R17).
func GetInfo(value string, opts ...GetInfoOption) (Info, error) {
	o := norm.Options(opts)
	const fn = "boleto.getInfo"
	firstDay, err := firstDayOf(o.asOf)
	if err != nil {
		return Info{}, err
	}
	barcode, dvOK, err := read(fn, value)
	if err != nil {
		return Info{}, err
	}
	if !dvOK {
		return Info{}, norm.Fail(
			brasilinterface.KindInvalidCheckDigit, fn, "", "boleto.R14", "check digits do not match",
		)
	}
	if barcode[0] == '8' {
		return slipInfo(barcode), nil
	}
	return bankInfo(fn, barcode, firstDay)
}

// firstDayOf is the first day of the 9000-day cycle the due-date factors count from (boleto.R13, R19).
func firstDayOf(asOf *string) (int64, error) {
	if asOf == nil {
		return restart, nil
	}
	day, ok := calendar.Parse(*asOf)
	if !ok {
		return 0, norm.Fail(
			brasilinterface.KindInvalidArgument, "boleto.getInfo", "asOf", "boleto.R23", "asOf is not an ISO date",
		)
	}
	return day - cycle/2 + 1, nil
}

// bankInfo is the fields of a bancário barcode (boleto.R16 to R18).
func bankInfo(fn, barcode string, firstDay int64) (Info, error) {
	if barcode[:3] == "988" {
		return Info{}, norm.Fail(
			brasilinterface.KindUnsupported, fn, "", "boleto.R17", "the fields of bank 988 are on hold",
		)
	}
	due, err := dueDate(fn, barcode[5:9], firstDay)
	if err != nil {
		return Info{}, err
	}
	bank, currency, amount := barcode[:3], barcode[3:4], amountOf(barcode[9:19])
	return Info{
		Type:      "bancario",
		BankCode:  &bank,
		Currency:  &currency,
		DueDate:   due,
		Amount:    &amount,
		FreeField: barcode[19:44],
	}, nil
}

// read returns the barcode of a value and whether its check digits match. A value of the wrong shape is
// invalid_input (boleto.R1, R3, R8).
func read(fn, value string) (barcode string, dvOK bool, err error) {
	s, err := norm.Require(fn, value, shape)
	if err != nil {
		return "", false, err
	}
	isSlip := s[0] == '8'
	if !wellFormed(len(s), isSlip) || (isSlip && (s[2] < '6' || s[2] > '9')) {
		return "", false, norm.Fail(brasilinterface.KindInvalidInput, fn, "", "boleto.R1", "value has the wrong shape")
	}
	digitRule := digitRuleFor(isSlip, s[2])
	barcode, lineOK := barcodeOf(s, digitRule)
	dvAt := 4
	if isSlip {
		dvAt = 3
	}
	rest := barcode[:dvAt] + barcode[dvAt+1:]
	return barcode, lineOK && digitRule(rest) == digit(barcode[dvAt]), nil
}

// wellFormed is the length rule: a barcode, a bancário payment line (not starting with 8), or an arrecadação
// payment line (starting with 8).
func wellFormed(n int, isSlip bool) bool {
	return n == barcodeLen || (n == bankLineLen && !isSlip) || (n == slipLineLen && isSlip)
}

// digitRuleFor is the digit rule of a barcode and of each block of a slip, by its identifier (boleto.R4, R8).
func digitRuleFor(isSlip bool, identifier byte) func(string) int {
	switch {
	case !isSlip:
		return bankDigit
	case identifier == '6' || identifier == '7':
		return mod10
	default:
		return mod11Cyclic
	}
}

// barcodeOf returns the barcode of a value, and whether the check digits of its lines match (boleto.R5, R6,
// R10). A barcode is its own value.
func barcodeOf(s string, digitRule func(string) int) (string, bool) {
	switch len(s) {
	case bankLineLen:
		// The DAC and the value come last in the line, and first in the barcode (boleto.R6).
		barcode := s[:4] + s[32:] + s[4:9] + s[10:20] + s[21:31]
		return barcode, partsOK(s, []int{10, 21, 32}, mod10)
	case slipLineLen:
		barcode := s[:11] + s[12:23] + s[24:35] + s[36:47]
		return barcode, partsOK(s, []int{12, 24, 36, 48}, digitRule)
	}
	return s, true
}

// partsOK reports whether each part of line, cut at ends, ends in the digit digitRule gives for the rest of it.
func partsOK(line string, ends []int, digitRule func(string) int) bool {
	start := 0
	for _, end := range ends {
		part := line[start:end]
		start = end
		if digitRule(part[:len(part)-1]) != digit(part[len(part)-1]) {
			return false
		}
	}
	return true
}

// dueDate is the date with the factor in the cycle from firstDay (boleto.R13). Factor 0000 has no date (R18).
// Factors 0001 to 0999 are invalid_input (R20).
func dueDate(fn, factorText string, firstDay int64) (*string, error) {
	factor, _ := strconv.Atoi(factorText)
	switch {
	case factor == 0:
		var none *string // a barcode with no due date has none (boleto.R18)
		return none, nil
	case factor < 1000:
		return nil, norm.Fail(brasilinterface.KindInvalidInput, fn, "", "boleto.R20", "due-date factor is 0001 to 0999")
	}
	day := firstDay + euclid(int64(factor)-(firstDay-base), cycle)
	iso, ok := calendar.ISO(day)
	if !ok {
		return nil, norm.Fail(
			brasilinterface.KindInvalidArgument,
			fn,
			"asOf",
			"boleto.R19",
			"asOf puts the due date outside years 0001 to 9999",
		)
	}
	return &iso, nil
}

// slipInfo is the fields of an arrecadação barcode (boleto.R21, R22).
func slipInfo(b string) Info {
	segment, valueType := b[1:2], b[2:3]
	companyEnd := 19
	if segment == "6" {
		companyEnd = 23
	}
	company := b[15:companyEnd]
	info := Info{
		Type:      "arrecadacao",
		Segment:   &segment,
		ValueType: &valueType,
		CompanyId: &company,
		FreeField: b[companyEnd:44],
	}
	value := b[4:15]
	if valueType == "6" || valueType == "8" {
		amount := amountOf(value)
		info.Amount = &amount
	} else {
		info.Reference = &value
	}
	return info
}

// amountOf is centavos as an amount with two decimals: "000000012345" is "123.45" (boleto.R16, R22).
func amountOf(cents string) string {
	whole := strings.TrimLeft(cents[:len(cents)-2], "0")
	if whole == "" {
		whole = "0"
	}
	return whole + "." + cents[len(cents)-2:]
}

// bankDigit is the bancário DAC: a remainder of 0 or 1 gives 1 (boleto.R4).
func bankDigit(s string) int {
	return max(mod11Cyclic(s), 1)
}

// mod10 is the module-10 digit with weights 2 and 1 from the right, products above 9 summed by their digits
// (boleto.R5, R9).
func mod10(s string) int {
	sum, w := 0, 2
	for i := len(s) - 1; i >= 0; i-- {
		p := digit(s[i]) * w
		sum += p/10 + p%10
		w = 3 - w
	}
	return (10 - sum%10) % 10
}

// mod11Cyclic is the module-11 digit with weights 2 to 9 from the right, repeated (boleto.R4, R9). A remainder of
// 0 or 1 gives 0, and 10 gives 1.
func mod11Cyclic(s string) int {
	sum, w := 0, 2
	for i := len(s) - 1; i >= 0; i-- {
		sum += digit(s[i]) * w
		w++
		if w > 9 {
			w = 2
		}
	}
	if r := sum % 11; r >= 2 {
		return 11 - r
	}
	return 0
}

// digit is the value of an ASCII digit.
func digit(c byte) int {
	return int(c - '0')
}

// euclid is x modulo m, never negative.
func euclid(x, m int64) int64 {
	return (x%m + m) % m
}

// Format returns the digitable line of a 44-digit barcode (boleto.R24, R25). It checks the shape only, not the
// check digits. An arrecadacao identifier outside 6 to 9 is invalid_input (boleto.R8).
func Format(value string) (string, error) {
	s, err := norm.Require("boleto.format", value, barcodeShape)
	if err != nil {
		return "", err
	}
	if s[0] == '8' && (s[2] < '6' || s[2] > '9') {
		return "", norm.Fail(
			brasilinterface.KindInvalidInput, "boleto.format", "", "boleto.R8",
			"the identifier of an arrecadacao barcode is not 6 to 9",
		)
	}
	return ldOf(s), nil
}

// Generate returns a random bancario barcode of 44 digits, or its digitable line with WithFormatted(true). Test
// data only: the bank code does not start with 8 (boleto.R26), and the DAC is computed (boleto.R4).
func Generate(opts ...GenerateOption) string {
	o := norm.Options(opts)
	body := check.Chars(rand.Reader, 1, bankFirst) + check.Chars(rand.Reader, 2, check.Decimal) + "9" +
		check.Chars(rand.Reader, 1, "123456789") + check.Chars(rand.Reader, 38, check.Decimal)
	barcode := body[:4] + strconv.Itoa(bankDigit(body)) + body[4:]
	if o.formatted {
		return ldOf(barcode)
	}
	return barcode
}

// ldOf is the digitable line of a 44-digit barcode: four blocks of an arrecadacao with their check digits
// (boleto.R24), or the bancario layout (boleto.R25).
func ldOf(s string) string {
	if s[0] == '8' {
		digitRule := digitRuleFor(true, s[2])
		blocks := make([]string, 0, 4)
		for _, at := range []int{0, 11, 22, 33} {
			block := s[at : at+11]
			blocks = append(blocks, block+"-"+strconv.Itoa(digitRule(block)))
		}
		return strings.Join(blocks, " ")
	}
	a := s[:4] + s[19:24]
	b := s[24:34]
	c := s[34:44]
	a += strconv.Itoa(mod10(a))
	b += strconv.Itoa(mod10(b))
	c += strconv.Itoa(mod10(c))
	return a[:5] + "." + a[5:] + " " + b[:5] + "." + b[5:] + " " + c[:5] + "." + c[5:] +
		" " + s[4:5] + " " + s[5:19]
}
