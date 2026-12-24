import 'package:brasil_interface/cpf.dart' as cpf;
import 'package:test/test.dart';

void main() {
  test('trims Unicode White_Space only, not U+FEFF', () {
    expect(cpf.isValid('　724.245.617-70 '), isTrue);
    expect(cpf.isValid('﻿72424561770'), isFalse);
  });

  test('caps the raw input at 256 code points before any other work', () {
    expect(cpf.isValid('${' ' * 245}72424561770'), isTrue);
    expect(cpf.isValid('${' ' * 246}72424561770'), isFalse);
  });
}
