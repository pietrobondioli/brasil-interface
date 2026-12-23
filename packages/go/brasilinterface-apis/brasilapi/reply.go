package brasilapi

import (
	"encoding/json"
	"regexp"
	"strings"
)

// decimal is a JSON number in short decimal form: no exponent (brasilApi.R18). The raw bytes are checked, so a
// JSON string or an exponent is not a number here.
var decimal = regexp.MustCompile(`^-?\d+(\.\d+)?$`)

// digits is a run of ASCII digits.
var digits = regexp.MustCompile(`^\d+$`)

// digitsOf is whether text is count digits (brasilApi.R12, R14). Other text is a reply of the wrong shape.
func digitsOf(text string, count int) bool {
	return len(text) == count && digits.MatchString(text)
}

// The raw records of the replies, by the wire names of the reference. A pointer tells a missing or null key from
// an empty one; a nil list is a missing or null list.
type (
	rawBank struct {
		Ispb     *string `json:"ispb"`
		Name     *string `json:"name"`
		Code     *int    `json:"code"`
		FullName *string `json:"fullName"`
	}
	rawDdd struct {
		State  *string   `json:"state"`
		Cities []*string `json:"cities"`
	}
	rawHoliday struct {
		Date *string `json:"date"`
		Name *string `json:"name"`
		Type *string `json:"type"`
	}
	rawBrand struct {
		Valor *string `json:"valor"`
		Nome  *string `json:"nome"`
	}
	rawCnpj struct {
		Cnpj      *string `json:"cnpj"`
		Razao     *string `json:"razao_social"`
		Fantasia  *string `json:"nome_fantasia"`
		Situacao  *string `json:"descricao_situacao_cadastral"`
		Inicio    *string `json:"data_inicio_atividade"`
		Municipio *string `json:"municipio"`
		Uf        *string `json:"uf"`
		Cep       *string `json:"cep"`
	}
	rawIsbn struct {
		Isbn      *string   `json:"isbn"`
		Title     *string   `json:"title"`
		Subtitle  *string   `json:"subtitle"`
		Authors   []*string `json:"authors"`
		Publisher *string   `json:"publisher"`
		Year      *int      `json:"year"`
	}
	rawNcm struct {
		Codigo     *string `json:"codigo"`
		Descricao  *string `json:"descricao"`
		DataInicio *string `json:"data_inicio"`
		DataFim    *string `json:"data_fim"`
	}
	rawParticipant struct {
		Ispb       *string `json:"ispb"`
		Nome       *string `json:"nome"`
		Reduzido   *string `json:"nome_reduzido"`
		Modalidade *string `json:"modalidade_participacao"`
		Tipo       *string `json:"tipo_participacao"`
		Inicio     *string `json:"inicio_operacao"`
	}
	rawAvailability struct {
		Fqdn   *string `json:"fqdn"`
		Status *string `json:"status"`
	}
	rawRate struct {
		Nome  *string         `json:"nome"`
		Valor json.RawMessage `json:"valor"`
	}
	rawDay struct {
		Data     *string `json:"data"`
		Condicao *string `json:"condicao_desc"`
		Min      *int    `json:"min"`
		Max      *int    `json:"max"`
	}
	rawForecast struct {
		Cidade     *string  `json:"cidade"`
		Estado     *string  `json:"estado"`
		Atualizado *string  `json:"atualizado_em"`
		Clima      []rawDay `json:"clima"`
	}
)

func bankOf(r rawBank) (Bank, bool) {
	if r.Ispb == nil || r.Name == nil || r.FullName == nil {
		return Bank{}, false
	}
	return Bank{Ispb: *r.Ispb, Name: *r.Name, Code: r.Code, FullName: *r.FullName}, true
}

// dddOf is a DddInfo (brasilApi.R7).
func dddOf(r rawDdd) (DddInfo, bool) {
	cities, ok := textsOf(r.Cities)
	if r.State == nil || r.Cities == nil || !ok {
		return DddInfo{}, false
	}
	return DddInfo{State: *r.State, Cities: cities}, true
}

// textsOf is the texts of a list. A null element is not a text (C-ERR-2), so the list is refused.
func textsOf(items []*string) ([]string, bool) {
	out := make([]string, 0, len(items))
	for _, item := range items {
		if item == nil {
			return nil, false
		}
		out = append(out, *item)
	}
	return out, true
}

func holidayOf(r rawHoliday) (Holiday, bool) {
	if r.Date == nil || r.Name == nil || r.Type == nil {
		return Holiday{}, false
	}
	return Holiday{Date: *r.Date, Name: *r.Name, Category: *r.Type}, true
}

// brandOf is a FipeBrand; the reply's valor is the code (brasilApi.R10).
func brandOf(r rawBrand) (FipeBrand, bool) {
	if r.Valor == nil || r.Nome == nil {
		return FipeBrand{}, false
	}
	return FipeBrand{Code: *r.Valor, Name: *r.Nome}, true
}

func cnpjOf(r rawCnpj) (CnpjInfo, bool) {
	if r.Cnpj == nil || r.Razao == nil || r.Fantasia == nil || r.Situacao == nil ||
		r.Municipio == nil || r.Uf == nil || r.Cep == nil || !digitsOf(*r.Cep, 8) {
		return CnpjInfo{}, false
	}
	return CnpjInfo{
		Cnpj: *r.Cnpj, LegalName: *r.Razao, TradeName: *r.Fantasia, Status: *r.Situacao,
		OpenedOn: r.Inicio, City: *r.Municipio, Uf: *r.Uf, ZipCode: *r.Cep,
	}, true
}

func isbnOf(r rawIsbn) (IsbnBook, bool) {
	authors, ok := textsOf(r.Authors)
	if r.Isbn == nil || !digitsOf(*r.Isbn, 13) || r.Title == nil || r.Authors == nil || !ok {
		return IsbnBook{}, false
	}
	return IsbnBook{
		Isbn: *r.Isbn, Title: *r.Title, Subtitle: r.Subtitle, Authors: authors,
		Publisher: r.Publisher, Year: r.Year,
	}, true
}

// ncmOf is an NcmCode. The reply writes the code with dots (brasilApi.R14).
func ncmOf(r rawNcm) (NcmCode, bool) {
	if r.Codigo == nil || r.Descricao == nil || r.DataInicio == nil || r.DataFim == nil {
		return NcmCode{}, false
	}
	code := strings.ReplaceAll(*r.Codigo, ".", "")
	if !digitsOf(code, 8) {
		return NcmCode{}, false
	}
	return NcmCode{Code: code, Description: *r.Descricao, StartDate: *r.DataInicio, EndDate: *r.DataFim}, true
}

func participantOf(r rawParticipant) (PixParticipant, bool) {
	if r.Ispb == nil || r.Nome == nil || r.Reduzido == nil || r.Modalidade == nil || r.Tipo == nil {
		return PixParticipant{}, false
	}
	return PixParticipant{
		Ispb: *r.Ispb, Name: *r.Nome, ShortName: *r.Reduzido, Modality: *r.Modalidade,
		ParticipationType: *r.Tipo, StartedOn: r.Inicio,
	}, true
}

// availabilityOf reads only the three statuses the service gives (brasilApi.R17). Another one is a change of
// shape, not a value to guess.
func availabilityOf(r rawAvailability) (DomainAvailability, bool) {
	if r.Fqdn == nil || r.Status == nil {
		return DomainAvailability{}, false
	}
	switch *r.Status {
	case "AVAILABLE":
		return DomainAvailability{Domain: *r.Fqdn, Available: true}, true
	case "REGISTERED", "UNAVAILABLE":
		return DomainAvailability{Domain: *r.Fqdn, Available: false}, true
	}
	return DomainAvailability{}, false
}

// rateOf is a Rate. The value must be a decimal JSON number with no exponent (brasilApi.R18), in its digits as the
// reply sends them, without the zeros after the point.
func rateOf(r rawRate) (Rate, bool) {
	if r.Nome == nil || !decimal.Match(r.Valor) {
		return Rate{}, false
	}
	return Rate{Name: *r.Nome, Value: shortDecimal(string(r.Valor))}, true
}

// shortDecimal drops the zeros after the point, and the point when nothing follows it: 13.50 is 13.5, 13.0 is 13.
func shortDecimal(text string) string {
	if !strings.Contains(text, ".") {
		return text
	}
	return strings.TrimRight(strings.TrimRight(text, "0"), ".")
}

func dayOf(r rawDay) (CptecDay, bool) {
	if r.Data == nil || r.Condicao == nil {
		return CptecDay{}, false
	}
	return CptecDay{Date: *r.Data, Condition: *r.Condicao, Min: r.Min, Max: r.Max}, true
}

// forecastOf is a CptecForecast; its days are read by dayOf, in order (brasilApi.R20).
func forecastOf(r rawForecast) (CptecForecast, bool) {
	if r.Cidade == nil || r.Estado == nil || r.Atualizado == nil {
		return CptecForecast{}, false
	}
	days, ok := all(r.Clima, dayOf)
	if !ok {
		return CptecForecast{}, false
	}
	return CptecForecast{City: *r.Cidade, State: *r.Estado, UpdatedOn: *r.Atualizado, Days: days}, true
}

// all converts each record of a list, or refuses the list when a record is refused or the list is missing.
func all[R, T any](raw []R, conv func(R) (T, bool)) ([]T, bool) {
	if raw == nil {
		return nil, false
	}
	out := make([]T, 0, len(raw))
	for _, r := range raw {
		v, ok := conv(r)
		if !ok {
			return nil, false
		}
		out = append(out, v)
	}
	return out, true
}
