// Package brasilinterface holds the one error type of every domain package (conventions C-ERR-3, C-ERR-4).
//
// The domain packages are cpf, cnpj, pis, cnh, renavam, voterid, ie, boleto, pixcode, currency, date and
// municipality. A function that fails returns an *Error. Use errors.As to read its Kind and Function, or errors.Is
// with a sentinel such as ErrInvalidInput to test the kind.
package brasilinterface
