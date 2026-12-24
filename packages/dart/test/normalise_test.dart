import 'package:brasil_interface/cpf.dart' as cpf;
import 'package:test/test.dart';

void main() {
  test('trims Unicode White_Space only, not U+FEFF', () {
    expect(cpf.isValid('　172.868.097-25 '), isTrue);
    expect(cpf.isValid('﻿17286809725'), isFalse);
  });

  test('caps the raw input at 256 code points before any other work', () {
    expect(cpf.isValid('${' ' * 245}17286809725'), isTrue);
    expect(cpf.isValid('${' ' * 246}17286809725'), isFalse);
  });
}
