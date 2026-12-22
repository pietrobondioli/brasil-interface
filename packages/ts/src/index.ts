export * as cpf from "./domains/cpf.js";
export * as cnpj from "./domains/cnpj.js";
export * as pis from "./domains/pis.js";
export * as cnh from "./domains/cnh.js";
export * as voterId from "./domains/voterId.js";
export * as renavam from "./domains/renavam.js";
export * as ie from "./domains/ie.js";
export * as municipality from "./domains/municipality.js";
export * as currency from "./domains/currency.js";
export * as date from "./domains/date.js";
export * as pixCode from "./domains/pixCode.js";
export * as boleto from "./domains/boleto.js";
export * as cep from "./domains/cep.js";
export * as email from "./domains/email.js";
export * as licensePlate from "./domains/licensePlate.js";
export * as phone from "./domains/phone.js";
export * as legalProcess from "./domains/legalProcess.js";
export * as caepf from "./domains/caepf.js";
export * as cei from "./domains/cei.js";
export * as cno from "./domains/cno.js";
export * as rg from "./domains/rg.js";
export * as nfeKey from "./domains/nfeKey.js";
export * as nfseKey from "./domains/nfseKey.js";
export { BrasilInterfaceError, type ErrorKind } from "./errors.js";
export type { Mode } from "./options.js";

/** The spec version this package implements (C-VER-1). Matches `specVersion` in `spec/catalog/catalog.json`. */
export const SPEC_VERSION = "0.1.0";
