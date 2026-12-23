package nbs_test

import (
	"errors"
	"strings"
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/nbs"
)

const (
	code       = "101011100"
	dotted     = "1.0101.11.00"
	disputed   = "1.0402.11.10"
	ruleR1     = "nbs.R1"
	wrongShape = "2.0101.11.00"
)

// wantError checks that err is an invalid_input library error raised by fn with rule (C-ERR-3). It never compares
// messages.
func wantError(t *testing.T, err error, fn string) {
	t.Helper()
	var e *brasilinterface.Error
	if !errors.As(err, &e) {
		t.Fatalf("err = %v, want a library error", err)
	}
	if e.Kind != brasilinterface.KindInvalidInput || e.Function != fn || e.Rule != ruleR1 {
		t.Fatalf("error = {%s %s %s}, want {invalid_input %s %s}", e.Kind, e.Function, e.Rule, fn, ruleR1)
	}
}

func TestIsValid(t *testing.T) {
	t.Parallel()
	for _, v := range []string{dotted, code, " 1 0101.11.00\n", "1.0101..11.00"} {
		if !nbs.IsValid(v) {
			t.Errorf("IsValid(%q) = false, want true", v)
		}
	}
	for _, v := range []string{
		"1.0101.2", "1.0101.99.00", disputed, "1.0402.11.11", wrongShape, "1.0101.11", "1-0101-11-00",
		"１.0101.11.00", "", strings.Repeat("1", 257),
	} {
		if nbs.IsValid(v) {
			t.Errorf("IsValid(%q) = true, want false", v)
		}
	}
}

func TestGetFound(t *testing.T) {
	t.Parallel()
	want := nbs.Info{
		Code:  code,
		Title: "Serviços de construção de edificações residenciais de um e dois pavimentos",
	}
	if got, ok := nbs.Get(dotted); !ok || got != want {
		t.Errorf("Get(%q) = %+v, %v, want %+v, true", dotted, got, ok, want)
	}
	got, ok := nbs.Get("1.2003.24.00")
	if !ok || !strings.HasPrefix(got.Title, "Serviços de instalação de maquinários, equipamentos, ") {
		t.Errorf("Get(1.2003.24.00) = %+v, %v, want its title", got, ok)
	}
}

func TestGetNone(t *testing.T) {
	t.Parallel()
	for _, v := range []string{"1.0101.2", disputed, wrongShape, "", "   ", strings.Repeat("1", 257)} {
		if got, ok := nbs.Get(v); ok {
			t.Errorf("Get(%q) = %+v, true, want none", v, got)
		}
	}
}

func TestFormat(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{{code, dotted}, {" 1.0101.11.00 ", dotted}, {disputed, disputed}} {
		got, err := nbs.Format(c.in)
		if err != nil || got != c.want {
			t.Errorf("Format(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
	const fn = "nbs.format"
	_, err := nbs.Format("1.0101.11")
	wantError(t, err, fn)
	_, err = nbs.Format(wrongShape)
	wantError(t, err, fn)
	_, err = nbs.Format("")
	wantError(t, err, fn)
	_, err = nbs.Format(strings.Repeat("1", 257))
	wantError(t, err, fn)
}

func TestParse(t *testing.T) {
	t.Parallel()
	for _, c := range []struct{ in, want string }{{dotted, code}, {disputed, "104021110"}, {code, code}} {
		got, err := nbs.Parse(c.in)
		if err != nil || got != c.want {
			t.Errorf("Parse(%q) = %q, %v, want %q", c.in, got, err, c.want)
		}
	}
	// Parse does not check the table, but a wrong shape is still nbs.R1.
	_, err := nbs.Parse(wrongShape)
	wantError(t, err, "nbs.parse")
}
