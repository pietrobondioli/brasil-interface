# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.PixKey do
  @moduledoc """
  Pix key by format only: phone, e-mail, CPF, CNPJ or random key (pixKey.R1 to R9). Checks the
  format, not the DICT registration (DEC-302 to DEC-304).
  """

  alias BrasilInterface.Data.PixKeyAreaCodes
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The type of a valid Pix key: phone, email, cpf, cnpj or random (pixKey.getInfo)."
    @enforce_keys [:type]
    defstruct [:type]

    @type t :: %__MODULE__{type: String.t()}
  end

  @phone ~r/\A\+55[1-9]{2}9[0-9]{8}\z/
  # DEC-304: printable ASCII with no space; the "@" is checked by R9 on its own.
  @email ~r/\A[\x21-\x7E]+\z/
  @email_max 77
  @cpf ~r/\A[0-9]{11}\z/
  @cnpj ~r/\A[0-9A-Z]{14}\z/
  @random ~r/\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\z/
  @cpf_dv1 [10, 9, 8, 7, 6, 5, 4, 3, 2]
  @cpf_dv2 [11, 10, 9, 8, 7, 6, 5, 4, 3, 2]
  @cnpj_dv1 [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
  @cnpj_dv2 [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

  @doc "Whether `value` is a Pix key of one of the five types, by format (pixKey.R1 to R9). Never raises for a value."
  @spec valid?(term()) :: boolean()
  def valid?(value), do: match?({:ok, _type}, reading(value))

  @doc "The type of a key that is valid by format (pixKey.getInfo). Invalid_input names the rule it fails."
  @spec get_info(term()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    case reading(value) do
      {:ok, type} ->
        {:ok, %Info{type: type}}

      {:error, rule} ->
        {:error,
         Error.new(
           :invalid_input,
           "pixKey.getInfo",
           "pixKey.getInfo: the value is not a Pix key",
           rule
         )}
    end
  end

  # The type of the value when it passes its format, or the rule it fails (R1 to R6, R9).
  defp reading(value) do
    case Normalise.bounded(value) do
      nil -> {:error, "pixKey.R1"}
      "+" <> _rest = s -> phone(s)
      s -> if String.contains?(s, "@"), do: email(s), else: document(s)
    end
  end

  defp phone(s) do
    if Regex.match?(@phone, s) and binary_part(s, 3, 2) in ddds(),
      do: {:ok, "phone"},
      else: {:error, "pixKey.R2"}
  end

  # R3, R9: exactly one "@" with a part on each side, then printable ASCII of at most 77 characters.
  defp email(s) do
    parts = String.split(s, "@")

    cond do
      length(parts) != 2 or Enum.any?(parts, &(&1 == "")) -> {:error, "pixKey.R9"}
      Regex.match?(@email, s) and codepoint_count(s) <= @email_max -> {:ok, "email"}
      true -> {:error, "pixKey.R3"}
    end
  end

  defp document(s) do
    case codepoint_count(s) do
      11 -> if cpf_ok?(s), do: {:ok, "cpf"}, else: {:error, "pixKey.R4"}
      14 -> if cnpj_ok?(s), do: {:ok, "cnpj"}, else: {:error, "pixKey.R5"}
      36 -> if Regex.match?(@random, s), do: {:ok, "random"}, else: {:error, "pixKey.R6"}
      _length -> {:error, "pixKey.R1"}
    end
  end

  # R4: 11 digits, not all the same, with the two check digits of a CPF (R3 to R5). DEC-303.
  defp cpf_ok?(s) do
    Regex.match?(@cpf, s) and not Digits.all_same?(s) and check_digit?(s, 9, @cpf_dv1) and
      check_digit?(s, 10, @cpf_dv2)
  end

  # R5: 14 characters `0-9` and `A-Z`, with the two check digits of a CNPJ (R5, R6). DEC-303.
  defp cnpj_ok?(s) do
    Regex.match?(@cnpj, s) and check_digit?(s, 12, @cnpj_dv1) and check_digit?(s, 13, @cnpj_dv2)
  end

  defp check_digit?(s, at, weights) do
    s
    |> binary_part(0, at)
    |> Digits.weighted_sum(weights)
    |> Digits.mod11()
    |> Kernel.==(Digits.value_at(s, at))
  end

  # R2: the DDD must be one of the 67 codes of the table (strict mode, DEC-65).
  defp ddds, do: Enum.map(PixKeyAreaCodes.rows(), fn [ddd] -> ddd end)

  defp codepoint_count(s), do: length(String.codepoints(s))
end
