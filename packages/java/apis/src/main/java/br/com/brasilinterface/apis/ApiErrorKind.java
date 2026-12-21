package br.com.brasilinterface.apis;

/** The closed set of error kinds of the API clients (conventions C-ERR-2 and C-ERR-4). */
public enum ApiErrorKind {
  NETWORK,
  TIMEOUT,
  NOT_FOUND,
  RATE_LIMITED,
  AUTH,
  UPSTREAM,
  INVALID_ARGUMENT,
  INVALID_INPUT
}
