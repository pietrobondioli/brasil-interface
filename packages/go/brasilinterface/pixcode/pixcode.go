// Package pixcode reads and builds Pix codes: the BR Code payload behind a Pix QR code (pixCode.R1 to R35).
package pixcode

import (
	"regexp"
	"slices"
	"strings"
	"unicode/utf8"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

const (
	// maxChars is the cap of this domain, instead of the 256 of C-NORM-8 (pixCode.R1).
	maxChars = 512
	pixGUI   = "br.gov.bcb.pix"
	// noTxid is the txid of a code with no transaction id (pixCode.R19).
	noTxid = "***"
	// maxTemplate is the length of a Pix template, which has a two-digit length (pixCode.R16).
	maxTemplate = 99
	ruleR2      = "pixCode.R2"
	ruleR23     = "pixCode.R23"
	// fieldDescription is the field a build names for a description, and for the template that is too long.
	fieldDescription = "description"
)

// Info is what GetInfo reads from a code. Optional fields are nil when the code has none.
type Info struct {
	PixKey       *string `json:"pixKey"`
	Url          *string `json:"url"`
	Description  *string `json:"description"`
	Amount       *string `json:"amount"`
	Txid         string  `json:"txid"`
	MerchantName string  `json:"merchantName"`
	MerchantCity string  `json:"merchantCity"`
}

// Input holds the fields of a static code for Build. Optional fields are nil when not given.
type Input struct {
	PixKey       string  `json:"pixKey"`
	MerchantName string  `json:"merchantName"`
	MerchantCity string  `json:"merchantCity"`
	Amount       *string `json:"amount"`
	Txid         *string `json:"txid"`
	Description  *string `json:"description"`
}

// IsValid reports whether value is a Pix code with the right CRC. It never fails (pixCode.R30).
func IsValid(value string) bool {
	_, rule := read(value)
	return rule == "" && crcOK(value)
}

// GetInfo returns the fields of a Pix code. A bad layout is invalid_input; a right layout with a wrong CRC is
// invalid_check_digit (pixCode.R30, C-SIG-6).
func GetInfo(value string) (Info, error) {
	const fn = "pixCode.getInfo"
	info, rule := read(value)
	if rule != "" {
		return Info{}, norm.Fail(brasilinterface.KindInvalidInput, fn, "", rule, "value is not a Pix code")
	}
	if !crcOK(value) {
		return Info{}, norm.Fail(brasilinterface.KindInvalidCheckDigit, fn, "", "pixCode.R9", "CRC does not match")
	}
	return info, nil
}

// Build returns the payload of a static code, which has no point of initiation so it can be paid more than
// once (pixCode.R31, R32). Nothing is trimmed or changed; a bad field is invalid_argument, named by its rule.
func Build(input Input) (string, error) {
	const fn = "pixCode.build"
	txid := noTxid
	if input.Txid != nil {
		txid = *input.Txid
	}
	pix := tlv("00", pixGUI) + tlv("01", input.PixKey)
	if input.Description != nil {
		pix += tlv("02", *input.Description)
	}
	if field, rule := buildFault(input, txid, pix); rule != "" {
		return "", norm.Fail(brasilinterface.KindInvalidArgument, fn, field, rule, "bad "+field)
	}
	body := tlv("00", "01") + tlv("26", pix) + tlv("52", "0000") + tlv("53", "986")
	if input.Amount != nil {
		body += tlv("54", *input.Amount)
	}
	body += tlv("58", "BR") + tlv("59", input.MerchantName) + tlv("60", input.MerchantCity)
	body += tlv("62", tlv("05", txid)) + "6304"
	return body + crc16(body), nil
}

// buildFault is the first field of a build outside its rule, in the spec's order, with that rule. The template
// that is too long is named last, on description (R16). Both are "" when none is.
func buildFault(f Input, txid, pix string) (field, rule string) {
	if field, rule := partyFault(f); rule != "" {
		return field, rule
	}
	return valueFault(f, txid, pix)
}

// partyFault is the first fault in the key, the merchant's name and the merchant's city, in that order.
func partyFault(f Input) (field, rule string) {
	switch {
	case !text(f.PixKey, 77) || strings.Contains(f.PixKey, " "):
		return "pixKey", "pixCode.R33"
	case !printable(f.MerchantName):
		return "merchantName", ruleR2
	case !text(f.MerchantName, 25):
		return "merchantName", "pixCode.R24"
	case !printable(f.MerchantCity):
		return "merchantCity", ruleR2
	case !text(f.MerchantCity, 15):
		return "merchantCity", "pixCode.R25"
	}
	return "", ""
}

// valueFault is the first fault in the amount, the txid, the description and the template, in that order.
func valueFault(f Input, txid, pix string) (field, rule string) {
	switch {
	case f.Amount != nil && !isAmount(*f.Amount):
		return "amount", amountRule(*f.Amount)
	case !isTxid(txid):
		return "txid", "pixCode.R20"
	case f.Description != nil && !printable(*f.Description):
		return fieldDescription, ruleR2
	case f.Description != nil && !text(*f.Description, 72):
		return fieldDescription, "pixCode.R15"
	case len(pix) > maxTemplate:
		return fieldDescription, "pixCode.R16"
	}
	return "", ""
}

// read reads a payload: what it says, or the rule of its first failing check (pixCode.R1 to R27, R35). The checks
// run in the spec's order, so the first one that fails names the payload. The CRC is GetInfo's check, not this one.
func read(value string) (info Info, rule string) {
	payload := norm.Trim(value)
	if rule := textRule(payload); rule != "" {
		return Info{}, rule
	}
	p, rule := layout(payload)
	if rule != "" {
		return Info{}, rule
	}
	pix, rule := p.check()
	if rule != "" {
		return Info{}, rule
	}
	txid, _ := p.sub.get("05")
	name, _ := p.root.get("59")
	city, _ := p.root.get("60")
	return Info{
		PixKey:       ptr(pix, "01"),
		Url:          ptr(pix, "25"),
		Description:  ptr(pix, "02"),
		Amount:       ptr(p.root, "54"),
		Txid:         txid,
		MerchantName: name,
		MerchantCity: city,
	}, ""
}

// textRule is the rule of a payload over the cap or not valid UTF-8 (R1), or with a character that is not
// printable (R2).
func textRule(payload string) string {
	switch {
	case !utf8.ValidString(payload) || utf8.RuneCountInString(payload) > maxChars:
		return "pixCode.R1"
	case !printable(payload):
		return ruleR2
	}
	return ""
}

// parts are the fields of a payload: the root, the fields of field 62, and the fields of each template.
type parts struct {
	root, sub fields
	templates []fields
}

// layout reads the root and then each nested field: R3 for a bad root, R4 for a bad nested field.
func layout(payload string) (res parts, rule string) {
	root, ok := readFields(payload)
	if !ok {
		return parts{}, "pixCode.R3"
	}
	p := parts{root: root}
	for _, f := range root {
		if !nestedID(f.id) {
			continue
		}
		inner, ok := readFields(f.value)
		if !ok {
			return parts{}, "pixCode.R4"
		}
		p.add(f.id, inner)
	}
	return p, ""
}

// nestedID reports whether a root field holds fields of its own: a template (26 to 51) or field 62.
func nestedID(id string) bool {
	return id == "62" || isTemplateID(id)
}

// add keeps the fields of a nested root field: field 62 as sub, a template in order.
func (p *parts) add(id string, inner fields) {
	if id == "62" {
		p.sub = inner
		return
	}
	p.templates = append(p.templates, inner)
}

// check is the rule the parts break, in the spec's order, and the Pix template they hold.
func (p parts) check() (tpl fields, rule string) {
	if rule = rootRule(p.root, p.sub); rule != "" {
		return nil, rule
	}
	tpl, rule = pixRule(p.templates)
	if rule == "" {
		rule = rootValues(p.root, p.sub)
	}
	if rule == "" && (hasDup(p.sub) || slices.ContainsFunc(p.templates, hasDup)) {
		rule = "pixCode.R35"
	}
	return tpl, rule
}

// crcOK reports whether the last four characters of the trimmed value are the CRC of the rest (pixCode.R9).
func crcOK(value string) bool {
	payload := norm.Trim(value)
	cut := max(len(payload)-4, 0)
	return crc16(payload[:cut]) == payload[cut:]
}

// required are the root fields every payload has (pixCode.R7).
var required = []string{"00", "52", "53", "58", "59", "60", "62", "63"}

// rootRule is the rule the fixed fields of the root break (R5 to R10): a repeated field, field 00 not 01, a required
// field or the txid (05, in field 62) missing, or the CRC (63) not last, not four hex digits, or in lower case.
func rootRule(root, sub fields) string {
	if hasDup(root) {
		return "pixCode.R5"
	}
	if v, ok := root.get("00"); ok && v != "01" {
		return "pixCode.R6"
	}
	if missingField(root, sub) {
		return "pixCode.R7"
	}
	return crcRule(root)
}

// missingField reports whether a required field is absent from the root, or the txid is absent from field 62.
func missingField(root, sub fields) bool {
	for _, id := range required {
		if _, ok := root.get(id); !ok {
			return true
		}
	}
	_, ok := sub.get("05")
	return !ok
}

// crcRule is the rule of the CRC, field 63: last, then four hex digits in upper case (R8 to R10).
func crcRule(root fields) string {
	if root[len(root)-1].id != "63" {
		return "pixCode.R8"
	}
	crc, _ := root.get("63")
	switch {
	case !isHex(crc):
		return "pixCode.R9"
	case crc != strings.ToUpper(crc):
		return "pixCode.R10"
	}
	return ""
}

// pixRule is the Pix template, or the rule the templates break: every template has field 00 and there is one Pix
// template (R11, R12), and its fields are in range (R13 to R15, R17).
func pixRule(templates []fields) (tpl fields, rule string) {
	pix, rule := pixTemplate(templates)
	if rule != "" {
		return nil, rule
	}
	if rule := pixFieldRule(pix); rule != "" {
		return nil, rule
	}
	return pix, ""
}

// pixTemplate is the one template with the Pix GUI (R11, R12). A template without field 00 is R11.
func pixTemplate(templates []fields) (tpl fields, rule string) {
	var pix []fields
	for _, t := range templates {
		gui, ok := t.get("00")
		if !ok {
			return nil, "pixCode.R11"
		}
		if strings.EqualFold(gui, pixGUI) {
			pix = append(pix, t)
		}
	}
	switch {
	case len(pix) == 0:
		return nil, "pixCode.R11"
	case len(pix) > 1:
		return nil, "pixCode.R12"
	}
	return pix[0], ""
}

// pixFieldRule is the rule the fields of the Pix template break: a key or a URL (R13), then the ranges (R14, R15,
// R17).
func pixFieldRule(p fields) string {
	_, key := p.get("01")
	_, url := p.get("25")
	switch {
	case !key && !url:
		return "pixCode.R13"
	case !p.may("01", textOf(77)):
		return "pixCode.R14"
	case !p.may("02", textOf(72)):
		return "pixCode.R15"
	case !p.may("25", func(v string) bool { return text(v, 77) && !hasScheme(v) }):
		return "pixCode.R17"
	}
	return ""
}

// rootChecks are the fixed fields of the root that hold a value, in order, and the rule each breaks (R23 to R27).
var rootChecks = []struct {
	id   string
	ok   func(string) bool
	rule string
}{
	{"52", func(v string) bool { return len(v) == 4 && norm.Digits(v) }, ruleR23},
	{"53", equal("986"), ruleR23},
	{"58", equal("BR"), ruleR23},
	{"59", textOf(25), "pixCode.R24"},
	{"60", textOf(15), "pixCode.R25"},
	{"61", func(v string) bool { return v != "" }, "pixCode.R26"},
	{"01", func(v string) bool { return len(v) == 2 }, "pixCode.R27"},
}

// rootValues is the rule the values of the root break: the txid is not empty and field 62 is at most 29 characters
// (R18), the amount (R21, R22), then the fixed fields (R23 to R27).
func rootValues(root, sub fields) string {
	txid, _ := sub.get("05")
	v62, _ := root.get("62")
	if txid == "" || len(v62) > 29 {
		return "pixCode.R18"
	}
	if a, ok := root.get("54"); ok && !isAmount(a) {
		return amountRule(a)
	}
	for _, c := range rootChecks {
		if !root.may(c.id, c.ok) {
			return c.rule
		}
	}
	return ""
}

// amountRule is the rule of an amount that is not isAmount: R22 for a number written with a sign or a dot, of at
// most 13 characters, and R21 for any other form (pixCode.R21, R22).
func amountRule(a string) string {
	if len(a) <= 13 && amountChars.MatchString(a) {
		return "pixCode.R22"
	}
	return "pixCode.R21"
}

// amountChars is an amount as it is written, possibly signed or with decimals (pixCode.R21, R22).
var amountChars = regexp.MustCompile(`^[+-]?\d+(?:\.\d+)?$`)

// hasScheme reports whether v starts with a scheme and "://", whatever the scheme (pixCode.R17).
func hasScheme(v string) bool {
	scheme, _, ok := strings.Cut(v, "://")
	return ok && validScheme(scheme)
}

// validScheme is a letter, then letters, digits, + . or -.
func validScheme(s string) bool {
	if s == "" || !isLetter(s[0]) {
		return false
	}
	for i := range len(s) {
		if !isLetter(s[i]) && !isDigit(s[i]) && strings.IndexByte("+.-", s[i]) < 0 {
			return false
		}
	}
	return true
}

// isAmount is an amount: no sign, no leading zero but 0, at most two decimals (pixCode.R21, R22).
func isAmount(s string) bool {
	whole, cents, point := strings.Cut(s, ".")
	if !point {
		cents = "00"
	}
	wholeOK := whole == "0" || (len(whole) >= 1 && len(whole) <= 10 && whole[0] != '0')
	return wholeOK && norm.Digits(whole) && (len(cents) == 1 || len(cents) == 2) && norm.Digits(cents)
}

// isTxid is *** or 1 to 25 ASCII letters and digits (pixCode.R20).
func isTxid(t string) bool {
	if t == noTxid {
		return true
	}
	return len(t) >= 1 && len(t) <= 25 && allAlnum(t)
}

// allAlnum reports whether every byte of s is an ASCII letter or digit.
func allAlnum(s string) bool {
	for i := range len(s) {
		if !isLetter(s[i]) && !isDigit(s[i]) {
			return false
		}
	}
	return true
}

// isHex is four hex digits, either case (pixCode.R9). A lower-case one is pixCode.R10.
func isHex(v string) bool {
	if len(v) != 4 {
		return false
	}
	for i := range len(v) {
		if !isDigit(v[i]) && (v[i]|0x20 < 'a' || v[i]|0x20 > 'f') {
			return false
		}
	}
	return true
}

// ptr is the value of the field with the ID, or nil when it is absent.
func ptr(fs fields, id string) *string {
	v, ok := fs.get(id)
	if !ok {
		return nil
	}
	return &v
}

// text is 1 to limit printable ASCII characters.
func text(s string, limit int) bool {
	return len(s) >= 1 && len(s) <= limit && printable(s)
}

// textOf is text with its limit fixed.
func textOf(limit int) func(string) bool {
	return func(s string) bool { return text(s, limit) }
}

// equal is the rule that the value is want.
func equal(want string) func(string) bool {
	return func(v string) bool { return v == want }
}

// printable reports whether every byte is printable ASCII, U+0020 to U+007E (pixCode.R2).
func printable(s string) bool {
	for i := range len(s) {
		if s[i] < 0x20 || s[i] > 0x7e {
			return false
		}
	}
	return true
}

func isLetter(c byte) bool {
	return c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z'
}

func isDigit(c byte) bool {
	return c >= '0' && c <= '9'
}
