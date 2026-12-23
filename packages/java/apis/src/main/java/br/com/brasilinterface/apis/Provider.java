package br.com.brasilinterface.apis;

/** The CEP provider of {@link Cep#getAddressInfo(String, GetAddressInfoOptions)} (cep.R23). */
public enum Provider {
  /** ViaCEP, the default. It answers an unknown CEP exactly (cep.R26). */
  VIA_CEP,
  /** BrasilAPI. Its 404 also covers an outage (cep.R27, DEC-160). */
  BRASIL_API
}
