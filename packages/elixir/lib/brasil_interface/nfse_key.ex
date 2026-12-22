# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.NfseKey do
  @moduledoc """
  NFS-e access key: 50 characters (nfseKey.R1 to nfseKey.R11).

  `valid?/1` checks the shape, the federal identifier (nfseKey.R5) and the check digit
  (nfseKey.R8). `parse/1` checks the shape and the federal identifier. `get_info/1` needs a
  valid value.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The fields of a valid NFS-e access key (nfseKey.R9, nfseKey.R10)."
    defstruct [
      :municipality_code,
      :environment,
      :federal_id_kind,
      :federal_id,
      :number,
      :year_month,
      :series,
      :random_code,
      :check_digit
    ]

    @type t :: %__MODULE__{
            municipality_code: String.t(),
            environment: String.t(),
            federal_id_kind: String.t(),
            federal_id: String.t(),
            number: String.t(),
            year_month: String.t(),
            series: String.t(),
            random_code: String.t(),
            check_digit: String.t()
          }
  end

  @separators " "
  @shape ~r/\A[0-9]{9}[A-Z0-9]{12}[0-9]{19}[A-Z0-9]{9}[0-9]\z/

  @doc "Whether `value` is an NFS-e access key with a valid federal identifier and check digit (nfseKey.R1 to nfseKey.R8). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case checked_shape("nfseKey.isValid", value) do
      {:ok, s} -> check_digit?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the 50-character canonical form. The check digit is not checked."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: checked_shape("nfseKey.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "The fields of a valid NFS-e access key (nfseKey.R9, nfseKey.R10). A wrong check digit gives `invalid_check_digit`."
  @spec get_info(String.t()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- checked_shape("nfseKey.getInfo", value),
         :ok <- verify_check_digit("nfseKey.getInfo", s),
         do: {:ok, info(s)}
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(String.t()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  # Normalisation and the layout (R1 to R4), then the federal identifier (R5).
  defp checked_shape(function, value) do
    with {:ok, s} <- Normalise.canonical(function, value, @separators, @shape, &rule/1) do
      if federal_id_ok?(s),
        do: {:ok, s},
        else:
          {:error,
           Error.new(
             :invalid_input,
             function,
             "#{function}: the federal identifier has the wrong shape",
             "nfseKey.R5"
           )}
    end
  end

  # C-ERR-3: a character that is not a letter or digit is R2. A letter or digit outside the
  # alphabet of its position is R4. A 50-character value in the alphabet but in the wrong layout
  # is R4. Otherwise the length is wrong: R1. Text that is not valid UTF-8, or over 256 code
  # points, is R1 (the shape is nil).
  defp rule(nil), do: "nfseKey.R1"

  defp rule(shape) do
    cond do
      shape =~ ~r/[^\p{L}\p{N}]/u -> "nfseKey.R2"
      shape =~ ~r/[^0-9A-Z]/ -> "nfseKey.R4"
      byte_size(shape) == 50 -> "nfseKey.R4"
      true -> "nfseKey.R1"
    end
  end

  # R5: position 9 is `1` (CPF, then `000` and eleven digits at 13-23) or `2` (CNPJ, nothing more).
  defp federal_id_ok?(s) do
    case s do
      <<_prefix::binary-size(8), "1", "000", cpf::binary-size(11), _tail::binary>> ->
        cpf =~ ~r/\A[0-9]{11}\z/

      <<_prefix::binary-size(8), "2", _tail::binary>> ->
        true

      _other ->
        false
    end
  end

  defp check_digit?(s) do
    body = binary_part(s, 0, 49)
    Digits.key_check_digit(body) == Digits.value_at(s, 49)
  end

  defp verify_check_digit(function, s) do
    if check_digit?(s),
      do: :ok,
      else:
        {:error,
         Error.new(
           :invalid_check_digit,
           function,
           "#{function}: check digit does not match",
           "nfseKey.R8"
         )}
  end

  defp info(s) do
    <<municipality_code::binary-size(7), environment::binary-size(1),
      federal_id_kind::binary-size(1), federal_id::binary-size(14), number::binary-size(13),
      aa::binary-size(2), mm::binary-size(2), series::binary-size(5), random_code::binary-size(4),
      check_digit::binary-size(1)>> = s

    %Info{
      municipality_code: municipality_code,
      environment: environment,
      federal_id_kind: federal_id_kind,
      federal_id: federal_id,
      number: number,
      year_month: "20" <> aa <> "-" <> mm,
      series: series,
      random_code: random_code,
      check_digit: check_digit
    }
  end
end
