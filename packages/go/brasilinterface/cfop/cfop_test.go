package cfop_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cfop"
)

const (
	code5102  = "5.102"
	code9102  = "9.102"
	bare5102  = "5102"
	badLength = "5.9999"
	inbound   = "inbound"
	outbound  = "outbound"
	state     = "state"
	ruleR1    = "cfop.R1"
	ruleR2    = "cfop.R2"
)

// wantError checks that err is an invalid_input library error raised by fn with rule (C-ERR-3). It never compares
// messages.
func wantError(t *testing.T, err error, fn, rule string) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	if e.Kind != brasilinterface.KindInvalidInput || e.Function != fn || e.Rule != rule {
		t.Fatalf("error = {%s %s %s}, want {invalid_input %s %s}", e.Kind, e.Function, e.Rule, fn, rule)
	}
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{code5102, bare5102, " 5 102 ", "1.255", "5.949"} {
		if !cfop.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"1.100", "5.900", "4.102", code9102, "5.99", badLength, "5,102", "５.１０２", "", strings.Repeat("5", 257),
	} {
		if cfop.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestGetFound(t *testing.T) {
	t.Parallel()
	want := cfop.Info{
		Code:        "1.101",
		Description: "Compra para industrialização ou produção rural.",
		Direction:   inbound,
		Destination: state,
	}
	if got, ok := cfop.Get("1.101"); !ok || got != want {
		t.Errorf("Get(1.101) = %+v, %v, want %+v, true", got, ok, want)
	}
	for _, c := range []struct{ in, code, direction, destination string }{
		{bare5102, code5102, outbound, state},
		{"2.101", "2.101", inbound, "otherStates"},
		{"3.101", "3.101", inbound, "abroad"},
		{"6.101", "6.101", outbound, "otherStates"},
		{" 7 667 ", "7.667", outbound, "abroad"},
	} {
		got, ok := cfop.Get(c.in)
		if !ok || got.Code != c.code || got.Direction != c.direction || got.Destination != c.destination {
			t.Errorf("Get(%q) = %+v, %v, want code %s %s %s", c.in, got, ok, c.code, c.direction, c.destination)
		}
	}
}

func TestGetNone(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"1.100", "4.102", badLength, "", "5,102", "５.１０２", strings.Repeat("5", 257)} {
		if got, ok := cfop.Get(v); ok {
			t.Errorf("Get(%q) = %+v, true, want none", v, got)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{{bare5102, code5102}, {" 5 102 ", code5102}, {"9102", code9102}} {
		got, err := cfop.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
	const fn = "cfop.format"
	_, err := cfop.Format("510")
	wantError(t, err, fn, ruleR1)
	_, err = cfop.Format("5x02")
	wantError(t, err, fn, ruleR1)
	_, err = cfop.Format("5,102")
	wantError(t, err, fn, ruleR2)
	_, err = cfop.Format("")
	wantError(t, err, fn, ruleR1)
	_, err = cfop.Format(strings.Repeat("5", 257))
	wantError(t, err, fn, ruleR1)
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{{code5102, bare5102}, {code9102, "9102"}, {bare5102, bare5102}} {
		got, err := cfop.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
	// A wrong length is R1 and another symbol is R2. Parse does not check the table.
	_, err := cfop.Parse(badLength)
	wantError(t, err, "cfop.parse", ruleR1)
	_, err = cfop.Parse("5#102")
	wantError(t, err, "cfop.parse", ruleR2)
}
