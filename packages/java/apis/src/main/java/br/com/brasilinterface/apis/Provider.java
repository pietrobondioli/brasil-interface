package br.com.brasilinterface.apis;

/** The CEP provider of {@link Cep#getAddressInfo(String, GetAddressInfoOptions)} (cep.R16). */
public enum Provider {
  /** ViaCEP, the default. It answers an unknown CEP exactly (cep.R19). */
  VIA_CEP,
  /** BrasilAPI. Its 404 also covers an outage (cep.R20, DEC-118). */
  BRASIL_API
}
