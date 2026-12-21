package br.com.brasilinterface.apis;

import java.time.Duration;
import java.util.Optional;

/** Options of every client (C-NET-2). An option left out takes its default from the builder. */
public record ClientOptions(Optional<String> baseUrl, Duration timeout, String userAgent) {
  /** A builder with every option at its default. */
  public static Builder builder() {
    return new Builder();
  }

  /** Builds a {@link ClientOptions}. */
  public static final class Builder {
    private Optional<String> baseUrl = Optional.empty();
    private Duration timeout = Duration.ofSeconds(10);
    private String userAgent = "brasil-interface/" + Http.VERSION;

    private Builder() {}

    /** The root of the API, to use a proxy or a test server. Default: the public host. */
    public Builder baseUrl(String value) {
      this.baseUrl = Optional.ofNullable(value);
      return this;
    }

    /** The time each request may take, body included. Default 10 seconds. */
    public Builder timeout(Duration value) {
      this.timeout = value;
      return this;
    }

    /** The {@code User-Agent} header. */
    public Builder userAgent(String value) {
      this.userAgent = value;
      return this;
    }

    /** Builds the options. */
    public ClientOptions build() {
      return new ClientOptions(baseUrl, timeout, userAgent);
    }
  }
}
