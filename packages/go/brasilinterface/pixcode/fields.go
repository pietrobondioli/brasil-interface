package pixcode

import (
	"fmt"
	"strconv"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/internal/norm"
)

// hasDup reports whether a field ID repeats in fs (pixCode.R5, R35).
func hasDup(fs fields) bool {
	seen := map[string]bool{}
	for _, f := range fs {
		if seen[f.id] {
			return true
		}
		seen[f.id] = true
	}
	return false
}

// isTemplateID is an ID of a template that holds a Pix code, 26 to 51 (pixCode.R4).
func isTemplateID(id string) bool {
	return id >= "26" && id <= "51"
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

// may reports whether the field is absent, or rule holds for its value.
func (fs fields) may(id string, rule func(string) bool) bool {
	v, ok := fs.get(id)
	return !ok || rule(v)
}

// readFields reads one level of fields. It fails on a bad layout (pixCode.R3, R4). A repeated ID is hasDup's.
func readFields(s string) (fields, bool) {
	var out fields
	for s != "" {
		f, rest, ok := nextField(s)
		if !ok {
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
