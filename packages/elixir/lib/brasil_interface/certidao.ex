# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Certidao do
  @moduledoc """
  Código Nacional de Matrícula (CNM): 16 digits, shown `CCCCCC.L.NNNNNNN-DD` (certidao.R1 to R4).

  There is no `valid?/1`: it is on hold (DEC-2). `format/1` and `parse/1` check the shape and the
  book only. `get_info/1` also checks the check digits.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The four fields of a valid CNM (certidao.R8)."
    @enforce_keys [:cns, :book, :number, :check_digits]
    defstruct [:cns, :book, :number, :check_digits]

    @type t :: %__MODULE__{
            cns: String.t(),
            book: String.t(),
            number: String.t(),
            check_digits: String.t()
          }
  end

  @shape ~r/\A[0-9]{16}\z/
  @mask "dddddd.d.ddddddd-dd"
  @mask_chars String.to_charlist(@mask)
  @mask_length String.length(@mask)

  @doc "Return the mask `CCCCCC.L.NNNNNNN-DD`. The check digits are not checked."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- cnm("certidao.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 16 digits without the mask. The check digits are not checked."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: cnm("certidao.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "The four fields of a valid CNM (certidao.R4 for the check digits)."
  @spec get_info(String.t()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- cnm("certidao.getInfo", value) do
      if check_digits(binary_part(s, 0, 14)) == binary_part(s, 14, 2) do
        {:ok,
         %Info{
           cns: binary_part(s, 0, 6),
           book: binary_part(s, 6, 1),
           number: binary_part(s, 7, 7),
           check_digits: binary_part(s, 14, 2)
         }}
      else
        {:error,
         Error.new(
           :invalid_check_digit,
           "certidao.getInfo",
           "certidao.getInfo: wrong check digits",
           "certidao.R4"
         )}
      end
    end
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(String.t()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  # The 16 digits, with the book (certidao.R3) checked.
  defp cnm(function, value) do
    with {:ok, s} <- Normalise.canonical(function, unmask(value), "", @shape, &rule/1) do
      if binary_part(s, 6, 1) in ["2", "3"] do
        {:ok, s}
      else
        {:error,
         Error.new(:invalid_input, function, "#{function}: the book is not 2 or 3", "certidao.R3")}
      end
    end
  end

  # DEC-292: the separators count only where the mask puts them. Any other value is kept as it is,
  # so a separator anywhere else fails.
  defp unmask(value) do
    case Normalise.bounded(value) do
      nil -> value
      text -> strip(String.to_charlist(text), value)
    end
  end

  defp strip(chars, value) do
    if masked?(chars),
      do:
        chars
        |> Enum.zip(@mask_chars)
        |> Enum.filter(fn {_c, m} -> m == ?d end)
        |> Enum.map(&elem(&1, 0))
        |> List.to_string(),
      else: value
  end

  defp masked?(chars) do
    if length(chars) == @mask_length do
      chars
      |> Enum.zip(@mask_chars)
      |> Enum.all?(fn {c, m} -> m == ?d or c == m end)
    else
      false
    end
  end

  # C-ERR-3: a character that is neither a letter nor a number is R2. Not text, or over 256 code
  # points, a letter, a non-ASCII digit or a wrong length is R1.
  defp rule(shape) when is_binary(shape) do
    if shape =~ ~r/[^\p{L}\p{N}]/u, do: "certidao.R2", else: "certidao.R1"
  end

  defp rule(nil), do: "certidao.R1"

  # The check digits DD of the 14-digit number N: 98 - ((N x 100) mod 97), as two digits (R4).
  defp check_digits(n14) do
    r =
      n14
      |> String.to_charlist()
      |> Enum.reduce(0, fn c, acc -> rem(acc * 10 + c - 48, 97) end)

    dd = 98 - rem(r * 3, 97)

    dd
    |> Integer.to_string()
    |> String.pad_leading(2, "0")
  end
end
