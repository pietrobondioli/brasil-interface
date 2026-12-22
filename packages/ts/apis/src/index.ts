export * as bcbSgs from "./domains/bcbSgs.js";
export * as ibge from "./domains/ibge.js";
export { type ApiErrorKind, BrasilInterfaceApiError } from "./errors.js";
export type { ClientOptions } from "./http.js";

/** The spec version this package implements (C-VER-1). Matches `specVersion` in `spec/catalog/catalog.json`. */
export const SPEC_VERSION = "0.1.0";
