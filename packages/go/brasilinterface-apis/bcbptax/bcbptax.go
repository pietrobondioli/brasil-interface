// Package bcbptax reads the closing PTAX rate of a currency on a day from the BCB Olinda service (bcbPtax.R1 to R8).
package bcbptax

import (
	"context"
	"encoding/json"
	"fmt"
	"regexp"
	"strings"
	"unicode/utf8"

	apis "github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis/internal/calendar"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

const (
	function = "bcbPtax.getRate"
	baseURL  = "https://olinda.bcb.gov.br"
	closing  = "Fechamento PTAX" // bcbPtax.R4: the closing bulletin
)

var (
	currencyForm = regexp.MustCompile(`^[A-Z]{3}$`)
	decimal      = regexp.MustCompile(`^-?\d+(\.\d+)?$`)
)

// PtaxRate is the closing rate of one currency on one day. Buy and Sell are decimal texts, as the BCB writes
// them, without zeros after the point (bcbPtax.R4).
type PtaxRate struct {
	Date     string `json:"date"`
	Currency string `json:"currency"`
	Buy      string `json:"buy"`
	Sell     string `json:"sell"`
}

// rawRate is one bulletin of a reply. The texts are pointers, so a missing or null one is nil. The rates stay as
// JSON, so a number keeps its digits and anything else is seen (bcbPtax.R4).
type rawRate struct {
	Bulletin *string         `json:"tipoBoletim"`
	Time     *string         `json:"dataHoraCotacao"`
	Buy      json.RawMessage `json:"cotacaoCompra"`
	Sell     json.RawMessage `json:"cotacaoVenda"`
}

// GetRate returns the closing PTAX rate of currency on date (an ISO date), or nil when the BCB has none that day:
// a weekend, a holiday, a future date, or a code it does not publish (bcbPtax.R5).
//
// Errors: invalid_input for text that is too long or not valid text, and for a date that does not exist;
// invalid_argument for a currency that is not three ASCII letters; not_found and the kinds of C-ERR-2 otherwise.
func GetRate(ctx context.Context, currency, date string, opts ...apis.Option) (*PtaxRate, error) {
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	code, err := currencyOf(currency)
	if err != nil {
		return nil, err
	}
	day, ok := calendar.ParseISO(date)
	if !ok {
		return nil, client.Refuse(function, apis.KindInvalidInput, "date", "bcbPtax.R2", "not an ISO date")
	}
	row, err := bulletin(ctx, c, code, day)
	if err != nil {
		return nil, err
	}
	if row == nil {
		var none *PtaxRate
		return none, nil
	}
	buy, err := shortRate(c, row.Buy)
	if err != nil {
		return nil, err
	}
	sell, err := shortRate(c, row.Sell)
	if err != nil {
		return nil, err
	}
	return &PtaxRate{Date: calendar.ISO(day), Currency: code, Buy: buy, Sell: sell}, nil
}

// bulletin is the closing bulletin of code on day, or nil when there is none (bcbPtax.R4, R5). A 404 is not_found
// (R6).
func bulletin(ctx context.Context, c *client.Client, code string, day int64) (*rawRate, error) {
	y, m, d := calendar.Civil(day)
	reply, err := c.Get(ctx, fmt.Sprintf(
		"/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)"+
			"?@moeda='%s'&@dataCotacao='%02d-%02d-%04d'&$format=json", code, m, d, y))
	if err != nil {
		return nil, err
	}
	if reply.NotFound {
		return nil, c.Error(apis.KindNotFound, "bcbPtax.R6", "HTTP 404")
	}
	return closingOf(c, reply.Body)
}

// currencyOf is the currency after C-NORM-2 and C-NORM-5: three ASCII letters (bcbPtax.R1).
func currencyOf(value string) (string, error) {
	if client.OverCap(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, "currency", "bcbPtax.R1",
			"currency is over 256 code points")
	}
	if !utf8.ValidString(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, "currency", "bcbPtax.R1",
			"currency is not valid text")
	}
	code := asciiUpper(client.Trim(value))
	if !currencyForm.MatchString(code) {
		return "", client.Refuse(function, apis.KindInvalidArgument, "currency", "bcbPtax.R1",
			"currency must be three letters")
	}
	return code, nil
}

// asciiUpper upper-cases the ASCII letters of v only, so the dotless i does not become I.
func asciiUpper(v string) string {
	return strings.Map(func(r rune) rune {
		if r >= 'a' && r <= 'z' {
			return r - 'a' + 'A'
		}
		return r
	}, v)
}

// closingOf is the latest closing bulletin of a reply (bcbPtax.R4), or nil when it has none (R5). Every bulletin
// must have its bulletin and time texts.
func closingOf(c *client.Client, body []byte) (*rawRate, error) {
	var reply struct {
		Value []rawRate `json:"value"`
	}
	if err := c.Decode(body, &reply); err != nil {
		return nil, err
	}
	if reply.Value == nil {
		return nil, c.Shape()
	}
	for i := range reply.Value {
		if reply.Value[i].Bulletin == nil || reply.Value[i].Time == nil {
			return nil, c.Shape()
		}
	}
	return latest(reply.Value), nil
}

// latest is the closing bulletin with the latest time, or nil. The first of two with the same time wins.
func latest(rows []rawRate) *rawRate {
	var best *rawRate
	for i := range rows {
		r := &rows[i]
		if *r.Bulletin == closing && (best == nil || *r.Time > *best.Time) {
			best = r
		}
	}
	return best
}

// shortRate is a JSON number as short decimal text, with no exponent (bcbPtax.R4). Anything else is upstream.
func shortRate(c *client.Client, raw json.RawMessage) (string, error) {
	if !decimal.Match(raw) {
		return "", c.Shape()
	}
	return shortDecimal(string(raw)), nil
}

// shortDecimal drops the zeros after the point, and the point when nothing follows it: 13.50 is 13.5, 13.0 is 13.
func shortDecimal(text string) string {
	if !strings.Contains(text, ".") {
		return text
	}
	return strings.TrimRight(strings.TrimRight(text, "0"), ".")
}
