// Package pixcode reads and builds Pix codes: the BR Code payload behind a Pix QR code (pixCode.R1 to R35).
package pixcode

import (
	"fmt"
	"strconv"
	"strings"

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
	_, crcOK, ok := read(value)
	return ok && crcOK
}

// GetInfo returns the fields of a Pix code. A bad layout is invalid_input; a right layout with a wrong CRC is
// invalid_check_digit (pixCode.R30, C-SIG-6).
func GetInfo(value string) (Info, error) {
	const fn = "pixCode.getInfo"
	info, crcOK, ok := read(value)
	if !ok {
		return Info{}, norm.Fail(brasilinterface.KindInvalidInput, fn, "", "pixCode.R3", "value is not a Pix code")
	}
	if !crcOK {
		return Info{}, norm.Fail(brasilinterface.KindInvalidCheckDigit, fn, "", "pixCode.R30", "CRC does not match")
	}
	return info, nil
}

// Build returns the payload of a static code, which has no point of initiation so it can be paid more than
// once (pixCode.R31, R32). Nothing is trimmed or changed; a bad field is invalid_argument (pixCode.R34).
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
	if field, msg := buildFault(input, txid, pix); msg != "" {
		return "", norm.Fail(brasilinterface.KindInvalidArgument, fn, field, "pixCode.R34", msg)
	}
	body := tlv("00", "01") + tlv("26", pix) + tlv("52", "0000") + tlv("53", "986")
	if input.Amount != nil {
		body += tlv("54", *input.Amount)
	}
	body += tlv("58", "BR") + tlv("59", input.MerchantName) + tlv("60", input.MerchantCity)
	body += tlv("62", tlv("05", txid)) + "6304"
	return body + crc16(body), nil
}

// buildFault is the first field of a build outside its rule, with its message. Both are "" when none is.
func buildFault(f Input, txid, pix string) (field, msg string) {
	switch {
	case !text(f.PixKey, 77) || strings.Contains(f.PixKey, " "):
		return "pixKey", "bad pixKey"
	case !text(f.MerchantName, 25):
		return "merchantName", "bad merchantName"
	case !text(f.MerchantCity, 15):
		return "merchantCity", "bad merchantCity"
	case !optionalOK(f.Amount, isAmount):
		return "amount", "bad amount"
	case !isTxid(txid):
		return "txid", "bad txid"
	case !optionalOK(f.Description, textOf(72)):
		return "description", "bad description"
	case len(pix) > maxTemplate:
		return "description", "pixKey and description are too long together"
	}
	return "", ""
}

// optionalOK is the rule for a field that may be absent.
func optionalOK(v *string, rule func(string) bool) bool {
	return v == nil || rule(*v)
}

// read reads a payload. ok is false when a shape rule fails, which is every rule but the CRC (pixCode.R30).
// crcOK says whether the CRC matches the payload.
func read(value string) (info Info, crcOK, ok bool) {
	payload := norm.Trim(value)
	if len(payload) > maxChars || !printable(payload) {
		return Info{}, false, false
	}
	root, ok := readFields(payload)
	if !ok || !shapeOK(root) {
		return Info{}, false, false
	}
	info, ok = codeInfo(root)
	if !ok {
		return Info{}, false, false
	}
	cut := max(len(payload)-4, 0)
	return info, crc16(payload[:cut]) == payload[cut:], true
}

// codeInfo reads the receiver and the Pix template of a payload whose fixed fields are right (pixCode.R11 to
// R18, R25 to R26). ok is false when a rule fails.
func codeInfo(root fields) (Info, bool) {
	name, _ := root.get("59")
	city, _ := root.get("60")
	v62, _ := root.get("62")
	inner, ok := readFields(v62)
	if !ok {
		return Info{}, false
	}
	txid, _ := inner.get("05")
	if !text(name, 25) || !text(city, 15) || txid == "" {
		return Info{}, false
	}
	pix, ok := pixTemplate(root)
	if !ok || !pixOK(pix) {
		return Info{}, false
	}
	return Info{
		PixKey:       ptr(pix, "01"),
		Url:          ptr(pix, "25"),
		Description:  ptr(pix, "02"),
		Amount:       ptr(root, "54"),
		Txid:         txid,
		MerchantName: name,
		MerchantCity: city,
	}, true
}

// shapeOK checks the fields outside the Pix template: the CRC is last, and the fixed fields have their values
// (pixCode.R6 to R10, R18, R21 to R24, R26, R27).
func shapeOK(root fields) bool {
	return len(root) > 0 && root[len(root)-1].id == "63" && root.has("63", isHex) &&
		fixedOK(root) && rangedOK(root)
}

// fixedOK is the fields with one value (or a fixed length) each.
func fixedOK(root fields) bool {
	return root.has("00", equal("01")) &&
		root.may("01", func(v string) bool { return len(v) == 2 }) &&
		root.has("52", func(v string) bool { return len(v) == 4 && norm.Digits(v) }) &&
		root.has("53", equal("986")) &&
		root.may("54", isAmount) &&
		root.has("58", equal("BR"))
}

// rangedOK is the fields whose length is bounded.
func rangedOK(root fields) bool {
	return root.may("61", func(v string) bool { return v != "" }) &&
		root.has("62", func(v string) bool { return len(v) <= 29 })
}

// pixOK is the Pix template: a key or a URL, and each field within its length (pixCode.R13 to R17).
func pixOK(pix fields) bool {
	_, hasKey := pix.get("01")
	_, hasURL := pix.get("25")
	return (hasKey || hasURL) && pix.may("01", textOf(77)) && pix.may("02", textOf(72)) &&
		pix.may("25", func(v string) bool { return text(v, 77) && !hasScheme(v) })
}

// templates reads the templates 26 to 51 of a payload. Each one has field 00 (pixCode.R11).
func templates(root fields) ([]fields, bool) {
	var out []fields
	for _, f := range root {
		if !isTemplateID(f.id) {
			continue
		}
		tpl, ok := readFields(f.value)
		if !ok {
			return nil, false
		}
		if _, ok := tpl.get("00"); !ok {
			return nil, false
		}
		out = append(out, tpl)
	}
	return out, true
}

// isTemplateID is an ID of a template that holds a Pix code, 26 to 51 (pixCode.R4).
func isTemplateID(id string) bool {
	return id >= "26" && id <= "51"
}

// pixTemplate returns the one Pix template, whose GUI is pixGUI ignoring case. Two of them are invalid
// (pixCode.R11, R12).
func pixTemplate(root fields) (fields, bool) {
	all, ok := templates(root)
	if !ok {
		return nil, false
	}
	var pix []fields
	for _, t := range all {
		if gui, _ := t.get("00"); strings.EqualFold(gui, pixGUI) {
			pix = append(pix, t)
		}
	}
	if len(pix) != 1 {
		return nil, false
	}
	return pix[0], true
}

// field is one ID, two-digit length and value (pixCode.R3).
type field struct {
	id, value string
}

// fields is the fields of one level, in order.
type fields []field

// get returns the value of the field with the ID, if it is there.
func (fs fields) get(id string) (string, bool) {
	for _, f := range fs {
		if f.id == id {
			return f.value, true
		}
	}
	return "", false
}

// has reports whether the field is there and rule holds for its value.
func (fs fields) has(id string, rule func(string) bool) bool {
	v, ok := fs.get(id)
	return ok && rule(v)
}

// may reports whether the field is absent, or rule holds for its value.
func (fs fields) may(id string, rule func(string) bool) bool {
	v, ok := fs.get(id)
	return !ok || rule(v)
}

// readFields reads one level of fields. It fails on a bad layout or a repeated ID (pixCode.R3, R5, R35).
func readFields(s string) (fields, bool) {
	var out fields
	for s != "" {
		f, rest, ok := nextField(s)
		if !ok {
			return nil, false
		}
		if _, dup := out.get(f.id); dup {
			return nil, false
		}
		out = append(out, f)
		s = rest
	}
	return out, true
}

// nextField reads the field at the start of s, and returns the rest of s.
func nextField(s string) (field, string, bool) {
	if len(s) < 4 || !norm.Digits(s[:4]) {
		return field{}, "", false
	}
	n, _ := strconv.Atoi(s[2:4])
	rest := s[4:]
	if len(rest) < n {
		return field{}, "", false
	}
	return field{s[:2], rest[:n]}, rest[n:], true
}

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

// isHex is four hex digits, upper case (pixCode.R10).
func isHex(v string) bool {
	if len(v) != 4 {
		return false
	}
	for i := range len(v) {
		if !isDigit(v[i]) && (v[i] < 'A' || v[i] > 'F') {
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

// tlv is one field: ID, two-digit length, value (pixCode.R3).
func tlv(id, value string) string {
	return fmt.Sprintf("%s%02d%s", id, len(value), value)
}

// crc16 is CRC-16/CCITT-FALSE as four upper-case hex digits (pixCode.R9).
func crc16(s string) string {
	crc := uint16(0xFFFF)
	for i := range len(s) {
		crc ^= uint16(s[i]) << 8
		for range 8 {
			carry := crc&0x8000 != 0
			crc <<= 1
			if carry {
				crc ^= 0x1021
			}
		}
	}
	return fmt.Sprintf("%04X", crc)
}
