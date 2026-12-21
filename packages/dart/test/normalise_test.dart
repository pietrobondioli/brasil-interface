import 'package:brasil_interface/cpf.dart' as cpf;
import 'package:test/test.dart';

void main() {
  test('trims Unicode White_Space only, not U+FEFF', () {
    expect(cpf.isValid('　529.982.247-25 '), isTrue);
    expect(cpf.isValid('﻿52998224725'), isFalse);
  });

  test('caps the raw input at 256 code points before any other work', () {
    expect(cpf.isValid('${' ' * 245}52998224725'), isTrue);
    expect(cpf.isValid('${' ' * 246}52998224725'), isFalse);
  });
}
