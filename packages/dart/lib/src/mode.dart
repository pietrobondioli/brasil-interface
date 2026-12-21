/// Strict or permissive check (conventions C-MODE-1). Permissive is the
/// default.
enum Mode {
  /// Accepts every variant the source still allows.
  permissive,

  /// Accepts only the variants the source issues today. Always a subset of
  /// permissive (C-MODE-2).
  strict,
}
