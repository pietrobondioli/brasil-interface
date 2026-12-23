# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.ServiceItem do
  @moduledoc """
  Service list subitem, `N.NN`: item 1 to 40 with no leading zero, a dot, two digits (serviceItem.R1
  to serviceItem.R3).

  `valid?/1` and `get/1` answer for the 200 subitems with a wording.
  """

  alias BrasilInterface.Data.ServiceItemSubitems
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The record of a subitem: the code and the wording in force (serviceItem.R3)."
    defstruct [:code, :description]

    @type t :: %__MODULE__{code: String.t(), description: String.t()}
  end

  # C-NORM-3: the space is removed; the dot is part of the code. Item 1 to 40, no leading zero (R1).
  @separators " "
  @shape ~r/\A(?:[1-9]|[1-3][0-9]|40)\.[0-9]{2}\z/
  @rule "serviceItem.R1"

  @doc "Whether `value` is one of the 200 subitems with a wording (serviceItem.R2). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: get(value) != nil

  @doc "The record of a subitem, or nil when the value is not one of the 200. Never raises for its key."
  @spec get(String.t()) :: Info.t() | nil
  def get(value) do
    case canonical("serviceItem.get", value) do
      {:ok, s} -> Enum.find_value(ServiceItemSubitems.rows(), &info_of(&1, s))
      {:error, _error} -> nil
    end
  end

  defp info_of([code, description], s) do
    if code == s, do: %Info{code: code, description: description}
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, @rule)
end
