package cnpj_test

import (
	"fmt"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cnpj"
)

func ExampleIsValid() {
	_, _ = fmt.Println(cnpj.IsValid("11.222.333/0001-81"))
	_, _ = fmt.Println(cnpj.IsValid("11.222.333/0001-82"))
	// Output:
	// true
	// false
}

func ExampleFormat() {
	masked, _ := cnpj.Format("11222333000181")
	_, _ = fmt.Println(masked)
	// Output:
	// 11.222.333/0001-81
}
