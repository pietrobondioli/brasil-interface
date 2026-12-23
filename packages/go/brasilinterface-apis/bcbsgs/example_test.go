package bcbsgs_test

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"

	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/bcbsgs"
)

func ExampleGetSeries() {
	// A local server stands in for the Banco Central API, so the example runs offline.
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		_, _ = io.WriteString(w, `[{"data":"02/01/2024","valor":"-0.83"},{"data":"01/01/2024","valor":"0.42"}]`)
	}))
	defer s.Close()

	points, err := bcbsgs.GetSeries(context.Background(), 433, "2024-01-01", "2024-01-31", apis.WithBaseUrl(s.URL))
	if err != nil {
		_, _ = fmt.Println(err)
		return
	}
	for _, p := range points {
		_, _ = fmt.Println(p.Date, p.Value)
	}
	// Output:
	// 2024-01-01 0.42
	// 2024-01-02 -0.83
}
