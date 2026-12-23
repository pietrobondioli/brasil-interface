// Package bcbfocus reads the annual market expectations of one indicator from the BCB Focus survey (bcbFocus.R1 to
// R8).
package bcbfocus

import (
	"context"
	"encoding/json"
	"net/url"
	"regexp"
	"strconv"
	"strings"
	"unicode/utf8"

	apis "github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis/internal/calendar"
	"github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface-apis/internal/client"
)

const (
	function = "bcbFocus.getExpectations"
	baseURL  = "https://olinda.bcb.gov.br"
	route    = "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"
	order    = "$orderby=Data%20desc,DataReferencia%20desc&$format=json"
	jsonNull = "null"
)

var (
	decimalForm = regexp.MustCompile(`^-?\d+(\.\d+)?$`)
	integerForm = regexp.MustCompile(`^-?\d+$`)
)

// Expectation is one annual row of a survey. Decimals are texts, as the BCB writes them. Detail, Min, Max and
// Respondents are nil when the reply sends null (bcbFocus.R3).
type Expectation struct {
	Indicator         string  `json:"indicator"`
	Detail            *string `json:"detail"`
	SurveyDate        string  `json:"surveyDate"`
	ReferenceYear     string  `json:"referenceYear"`
	Mean              string  `json:"mean"`
	Median            string  `json:"median"`
	StandardDeviation string  `json:"standardDeviation"`
	Min               *string `json:"min"`
	Max               *string `json:"max"`
	Respondents       *int64  `json:"respondents"`
	BaseCount         int64   `json:"baseCount"`
}

// rawRow is one row of a reply. Each field stays as its JSON, so a missing field (nil) is told from a null one.
type rawRow struct {
	Indicator     json.RawMessage `json:"Indicador"`
	Detail        json.RawMessage `json:"IndicadorDetalhe"`
	Date          json.RawMessage `json:"Data"`
	ReferenceYear json.RawMessage `json:"DataReferencia"`
	Mean          json.RawMessage `json:"Media"`
	Median        json.RawMessage `json:"Mediana"`
	Deviation     json.RawMessage `json:"DesvioPadrao"`
	Min           json.RawMessage `json:"Minimo"`
	Max           json.RawMessage `json:"Maximo"`
	Respondents   json.RawMessage `json:"numeroRespondentes"`
	BaseCount     json.RawMessage `json:"baseCalculo"`
}

// GetExpectations returns every annual row of one indicator, newest survey first, from one request (bcbFocus.R4).
// An indicator with no rows gives an empty list (bcbFocus.R5).
//
// Errors: invalid_input for text that is too long or not valid text; invalid_argument for an indicator that is
// empty once trimmed; not_found and the kinds of C-ERR-2 otherwise.
func GetExpectations(ctx context.Context, indicator string, opts ...apis.Option) ([]Expectation, error) {
	c, err := client.New(ctx, function, baseURL, opts)
	if err != nil {
		return nil, err
	}
	name, err := indicatorOf(indicator)
	if err != nil {
		return nil, err
	}
	// The filter is an OData text: each quote is doubled, then the value is percent-encoded with %20 for a space
	// (bcbFocus.R2). url.QueryEscape writes a space as +, so it is replaced.
	quoted := strings.ReplaceAll(url.QueryEscape(strings.ReplaceAll(name, "'", "''")), "+", "%20")
	reply, err := c.Get(ctx, route+"?$filter=Indicador%20eq%20%27"+quoted+"%27&"+order)
	if err != nil {
		return nil, err
	}
	if reply.NotFound {
		return nil, c.Error(apis.KindNotFound, "bcbFocus.R6", "HTTP 404")
	}
	return expectationsOf(c, reply.Body)
}

// indicatorOf is the indicator after C-NORM-2: text of 256 code points at most, and not empty (bcbFocus.R1).
func indicatorOf(value string) (string, error) {
	if client.OverCap(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, "indicator", "bcbFocus.R1",
			"indicator is over 256 code points")
	}
	if !utf8.ValidString(value) {
		return "", client.Refuse(function, apis.KindInvalidInput, "indicator", "bcbFocus.R1",
			"indicator is not valid text")
	}
	name := client.Trim(value)
	if name == "" {
		return "", client.Refuse(function, apis.KindInvalidArgument, "indicator", "bcbFocus.R1", "indicator is empty")
	}
	return name, nil
}

// expectationsOf reads the rows of a reply, in order (bcbFocus.R3). A reply whose list or row is not whole is upstream.
func expectationsOf(c *client.Client, body []byte) ([]Expectation, error) {
	var reply struct {
		Value []rawRow `json:"value"`
	}
	if err := c.Decode(body, &reply); err != nil {
		return nil, err
	}
	if reply.Value == nil {
		return nil, c.Shape()
	}
	out := make([]Expectation, 0, len(reply.Value))
	for i := range reply.Value {
		e, ok := expectationOf(&reply.Value[i])
		if !ok {
			return nil, c.Shape()
		}
		out = append(out, e)
	}
	return out, nil
}

// expectationOf is one row, or false when a field is missing or of the wrong type.
func expectationOf(raw *rawRow) (Expectation, bool) {
	r := reader{ok: true}
	e := Expectation{
		Indicator:         r.text(raw.Indicator),
		Detail:            r.optText(raw.Detail),
		SurveyDate:        r.date(raw.Date),
		ReferenceYear:     r.text(raw.ReferenceYear),
		Mean:              r.decimal(raw.Mean),
		Median:            r.decimal(raw.Median),
		StandardDeviation: r.decimal(raw.Deviation),
		Min:               r.optDecimal(raw.Min),
		Max:               r.optDecimal(raw.Max),
		Respondents:       r.optCount(raw.Respondents),
		BaseCount:         r.count(raw.BaseCount),
	}
	return e, r.ok
}

// reader reads the fields of one row. ok turns false at the first field that is missing or of the wrong type, and
// the value read from it is not used.
type reader struct {
	ok bool
}

// text is a JSON string.
func (r *reader) text(raw json.RawMessage) string {
	var s string
	ok := len(raw) > 0 && raw[0] == '"' && json.Unmarshal(raw, &s) == nil
	r.ok = r.ok && ok
	return s
}

// date is a JSON string that is an ISO date which exists.
func (r *reader) date(raw json.RawMessage) string {
	s := r.text(raw)
	_, ok := calendar.ParseISO(s)
	r.ok = r.ok && ok
	return s
}

// optText is a JSON string, or nil for null.
func (r *reader) optText(raw json.RawMessage) *string {
	if string(raw) == jsonNull {
		return nil
	}
	s := r.text(raw)
	return &s
}

// decimal is a JSON number with no exponent, as short decimal text (bcbFocus.R3, brasilApi.R18).
func (r *reader) decimal(raw json.RawMessage) string {
	ok := decimalForm.Match(raw)
	r.ok = r.ok && ok
	return shortDecimal(string(raw))
}

// optDecimal is a decimal, or nil for null.
func (r *reader) optDecimal(raw json.RawMessage) *string {
	if string(raw) == jsonNull {
		return nil
	}
	s := r.decimal(raw)
	return &s
}

// count is a JSON number that is a whole number.
func (r *reader) count(raw json.RawMessage) int64 {
	n, err := strconv.ParseInt(string(raw), 10, 64)
	r.ok = r.ok && integerForm.Match(raw) && err == nil
	return n
}

// optCount is a whole number, or nil for null.
func (r *reader) optCount(raw json.RawMessage) *int64 {
	if string(raw) == jsonNull {
		return nil
	}
	n := r.count(raw)
	return &n
}

// shortDecimal drops the zeros after the point, and the point when nothing follows it: 13.50 is 13.5, 13.0 is 13.
func shortDecimal(text string) string {
	if !strings.Contains(text, ".") {
		return text
	}
	return strings.TrimRight(strings.TrimRight(text, "0"), ".")
}
