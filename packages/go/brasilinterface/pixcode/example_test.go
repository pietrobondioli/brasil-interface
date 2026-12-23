package pixcode_test

import (
	"fmt"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/pixcode"
)

func ExampleBuild() {
	code, err := pixcode.Build(pixcode.Input{
		PixKey:       "chave@exemplo.com.br",
		MerchantName: "LOJA EXEMPLO",
		MerchantCity: "SAO PAULO",
	})
	if err != nil {
		_, _ = fmt.Println(err)
		return
	}
	_, _ = fmt.Println(pixcode.IsValid(code))
	// Output:
	// true
}

func ExampleGetInfo() {
	code, _ := pixcode.Build(pixcode.Input{
		PixKey:       "chave@exemplo.com.br",
		MerchantName: "LOJA EXEMPLO",
		MerchantCity: "SAO PAULO",
	})
	info, err := pixcode.GetInfo(code)
	if err != nil {
		_, _ = fmt.Println(err)
		return
	}
	_, _ = fmt.Println(info.MerchantName, info.MerchantCity)
	// Output:
	// LOJA EXEMPLO SAO PAULO
}
