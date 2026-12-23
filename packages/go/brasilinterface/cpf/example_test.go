package cpf_test

import (
	"fmt"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cpf"
)

func ExampleIsValid() {
	_, _ = fmt.Println(cpf.IsValid("123.456.789-09"))
	_, _ = fmt.Println(cpf.IsValid("111.111.111-11"))
	// Output:
	// true
	// false
}

func ExampleFormat() {
	masked, _ := cpf.Format("12345678909")
	hidden, _ := cpf.Format("12345678909", cpf.WithObfuscate(true))
	_, _ = fmt.Println(masked)
	_, _ = fmt.Println(hidden)
	// Output:
	// 123.456.789-09
	// ***.456.789-**
}

func ExampleGetInfo() {
	info, err := cpf.GetInfo("123.456.789-09")
	if err != nil {
		_, _ = fmt.Println(err)
		return
	}
	_, _ = fmt.Println(info.FiscalRegion, info.States)
	// Output:
	// 9 [PR SC]
}
