package cnpj_test

import (
	"fmt"

	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cnpj"
)

func ExampleIsValid() {
	_, _ = fmt.Println(cnpj.IsValid("18.256.702/0001-04"))
	_, _ = fmt.Println(cnpj.IsValid("18.256.702/0001-05"))
	// Output:
	// true
	// false
}

func ExampleFormat() {
	masked, _ := cnpj.Format("18256702000104")
	_, _ = fmt.Println(masked)
	// Output:
	// 18.256.702/0001-04
}
