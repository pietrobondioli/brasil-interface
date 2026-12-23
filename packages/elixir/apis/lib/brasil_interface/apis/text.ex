# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Text do
  @moduledoc false
  # Text rules shared by the clients: the C-NORM-2 trim and the canonical UF (C-NORM-9).

  alias BrasilInterface.Apis.Error

  @ufs ~w(AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO)

  @doc "The canonical UF, or invalid_argument (C-NORM-9)."
  @spec uf(String.t(), term()) :: {:ok, String.t()} | {:error, Error.t()}
  def uf(function, value) do
    code = trim(value)
    uf = String.upcase(code)

    if Regex.match?(~r/\A[A-Za-z]{2}\z/, code) and uf in @ufs,
      do: {:ok, uf},
      else:
        {:error,
         Error.bad_argument(
           function,
           "uf",
           "C-NORM-9",
           "#{function}: uf is not one of the 27 codes"
         )}
  end

  # C-NORM-2: the White_Space set, listed on purpose (String.trim/1 also strips U+FEFF).
  # Text that is not valid UTF-8 is not text: it comes back unchanged (C-ERR-6). The lookbehind starts a
  # trailing run at its first space only: without it a long run inside the text takes quadratic time.
  @doc "The text without the C-NORM-2 spaces at its ends; empty when the value is not text."
  @spec trim(term()) :: String.t()
  def trim(value) when is_binary(value) do
    if String.valid?(value),
      do:
        Regex.replace(
          ~r/\A[\t-\r \x{85}\x{A0}\x{1680}\x{2000}-\x{200A}\x{2028}\x{2029}\x{202F}\x{205F}\x{3000}]+|(?<![\t-\r \x{85}\x{A0}\x{1680}\x{2000}-\x{200A}\x{2028}\x{2029}\x{202F}\x{205F}\x{3000}])[\t-\r \x{85}\x{A0}\x{1680}\x{2000}-\x{200A}\x{2028}\x{2029}\x{202F}\x{205F}\x{3000}]+\z/u,
          value,
          ""
        ),
      else: value
  end

  def trim(_value), do: ""

  @doc "C-NORM-8: whether text has more than 256 code points, counted before trim. Not text is not over."
  @spec over_cap?(term()) :: boolean()
  def over_cap?(value) when is_binary(value), do: length(String.codepoints(value)) > 256
  def over_cap?(_value), do: false
end
