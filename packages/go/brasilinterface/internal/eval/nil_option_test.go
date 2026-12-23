package eval_test

import (
	"testing"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/boleto"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cnpj"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cpf"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/currency"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/date"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/ie"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/pis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/voterid"
)

// A nil option is an absent one (C-OPT-2), and a panic is never an answer (C-ERR-6).
func TestANilOptionIsAbsent(t *testing.T) {
	t.Parallel()
	for name, call := range map[string]func(){
		"boleto.GetInfo":          func() { _, _ = boleto.GetInfo("", nil) },
		"cnpj.Generate":           func() { cnpj.Generate(nil) },
		"cpf.Format":              func() { _, _ = cpf.Format("", nil) },
		"cpf.Generate":            func() { cpf.Generate(nil) },
		"currency.ConvertToWords": func() { _, _ = currency.ConvertToWords("", nil) },
		"date.IsHoliday":          func() { _, _ = date.IsHoliday("", nil) },
		"date.GetHolidays":        func() { _, _ = date.GetHolidays(1, nil) },
		"ie.IsValid":              func() { _, _ = ie.IsValid("", "SP", nil) },
		"pis.Generate":            func() { pis.Generate(nil) },
		"voterid.IsValid":         func() { voterid.IsValid("", nil) },
	} {
		t.Run(name, func(t *testing.T) {
			t.Parallel()
			call()
		})
	}
}
