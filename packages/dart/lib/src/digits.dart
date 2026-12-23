import 'dart:math';

/// ASCII digits.
const String digits = '0123456789';

/// ASCII upper-case letters A to Z.
const String upperLetters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';

/// ASCII digits and upper-case letters: the alphabet of an alphanumeric
/// CNPJ position.
const String alnumUpper = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';

/// The random source of every generator. Tests replace it to force a retry.
Random random = Random.secure();

/// A uniform random integer in `[0, n)`.
int randomIndex(int n) => random.nextInt(n);

/// Character value: its code minus 48, so `0`-`9` give 0-9 and `A`-`Z` give
/// 17-42 (CNPJ R4).
int valueAt(String s, int i) => s.codeUnitAt(i) - 48;

/// Sum of the character values times [weights], left to right.
int weightedSum(String chars, List<int> weights) {
  var sum = 0;
  for (var i = 0; i < weights.length; i++) {
    sum += valueAt(chars, i) * weights[i];
  }
  return sum;
}

/// Mod-11 check digit (CPF R3, CNPJ R5, PIS R4): 0 for remainder 0 or 1, else
/// 11 minus it.
int mod11(int sum) {
  final r = sum % 11;
  return r < 2 ? 0 : 11 - r;
}

/// Weights 2 to 9 cycling from the right, as NF-e and NFS-e keys use (R5, R8):
/// the last character weighs 2.
List<int> weightsFromRight(int n) => [
  for (var i = 0; i < n; i++) (n - 1 - i) % 8 + 2,
];

/// The check digit of a key body (NF-e R5, NFS-e R8): mod 11 of the weighted
/// sum, with [weightsFromRight].
int keyCheckDigit(String body) =>
    mod11(weightedSum(body, weightsFromRight(body.length)));

/// Whether every character of [s] is the same.
bool allSame(String s) => s.codeUnits.toSet().length == 1;

/// [n] characters drawn uniformly from [alphabet].
String randomChars(int n, String alphabet) {
  return String.fromCharCodes(
    List.generate(n, (_) => alphabet.codeUnitAt(randomIndex(alphabet.length))),
  );
}

/// Writes [chars] into [pattern]: each `d` takes the next character, other
/// pattern characters stay.
String mask(String pattern, String chars) {
  var next = 0;
  final out = StringBuffer();
  for (final c in pattern.split('')) {
    out.write(c == 'd' ? chars[next++] : c);
  }
  return out.toString();
}
