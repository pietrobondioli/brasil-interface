package br.com.brasilinterface.apis;

/**
 * The options of {@link Cep#getAddressInfo(String, GetAddressInfoOptions)}: the provider, and the
 * client options of that provider (cep.R16, DEC-102).
 */
public final class GetAddressInfoOptions {
  private final Provider provider;
  private final ClientOptions client;

  private GetAddressInfoOptions(Builder builder) {
    this.provider = builder.provider;
    this.client = builder.client;
  }

  Provider provider() {
    return provider;
  }

  ClientOptions clientOptions() {
    return client;
  }

  /** A builder with every option at its default: ViaCEP, and the default client options. */
  public static Builder builder() {
    return new Builder();
  }

  /** Builds a {@link GetAddressInfoOptions}. */
  public static final class Builder {
    private Provider provider = Provider.VIA_CEP;
    private ClientOptions client = ClientOptions.builder().build();

    private Builder() {}

    /** The provider. Default {@link Provider#VIA_CEP}. */
    public Builder provider(Provider value) {
      this.provider = value;
      return this;
    }

    /** The client options. A {@code baseUrl} here replaces the chosen provider's address. */
    public Builder clientOptions(ClientOptions value) {
      this.client = value;
      return this;
    }

    /** Builds the options. */
    public GetAddressInfoOptions build() {
      return new GetAddressInfoOptions(this);
    }
  }
}
