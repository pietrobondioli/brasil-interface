package br.com.brasilinterface.apis;

import java.time.Duration;
import java.util.Optional;
import org.jspecify.annotations.Nullable;

/**
 * Options of every client (C-NET-2). An option left out, or set to null, takes its default from the
 * builder.
 */
public final class ClientOptions {
  private static final Duration DEFAULT_TIMEOUT = Duration.ofSeconds(10);
  private static final String DEFAULT_USER_AGENT = "brasil-interface/" + Http.VERSION;

  private final Optional<String> baseUrl;
  private final Duration timeout;
  private final String userAgent;

  private ClientOptions(Builder builder) {
    this.baseUrl = builder.baseUrl;
    this.timeout = builder.timeout;
    this.userAgent = builder.userAgent;
  }

  Optional<String> baseUrl() {
    return baseUrl;
  }

  Duration timeout() {
    return timeout;
  }

  String userAgent() {
    return userAgent;
  }

  /** A builder with every option at its default. */
  public static Builder builder() {
    return new Builder();
  }

  /** Builds a {@link ClientOptions}. */
  public static final class Builder {
    private Optional<String> baseUrl = Optional.empty();
    private Duration timeout = DEFAULT_TIMEOUT;
    private String userAgent = DEFAULT_USER_AGENT;

    private Builder() {}

    /** The root of the API, to use a proxy or a test server. Default: the public host. */
    public Builder baseUrl(@Nullable String value) {
      this.baseUrl = Optional.ofNullable(value);
      return this;
    }

    /** The time each request may take, body included. Default 10 seconds. */
    public Builder timeout(@Nullable Duration value) {
      this.timeout = value == null ? DEFAULT_TIMEOUT : value;
      return this;
    }

    /** The {@code User-Agent} header. */
    public Builder userAgent(@Nullable String value) {
      this.userAgent = value == null ? DEFAULT_USER_AGENT : value;
      return this;
    }

    /** Builds the options. */
    public ClientOptions build() {
      return new ClientOptions(this);
    }
  }
}
