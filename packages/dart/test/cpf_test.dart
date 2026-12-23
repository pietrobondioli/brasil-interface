import 'dart:math';

import 'package:brasil_interface/cpf.dart' as cpf;
import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/respond.dart';
import 'package:test/test.dart';

/// A random source that returns [_values] in turn, then starts again.
final class _Scripted implements Random {
  new(this._values);

  final List<int> _values;
  int _next = 0;

  @override
  int nextInt(int max) => _values[_next++ % _values.length];

  @override
  bool nextBool() => throw UnimplementedError();

  @override
  double nextDouble() => throw UnimplementedError();
}

void main() {
  test('isValid answers false, not an error, for a value that is not a string (C-SIG-1)', () {
    expect(respond('{"fn":"cpf.isValid","args":[52998224725]}'), {'returns': false});
  });

  test('draws again when the first base is one repeated digit', () {
    final saved = random;
    addTearDown(() => random = saved);
    random = _Scripted([0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9]);
    expect(cpf.generate(), '12345678909');
  });

  test('accepts masked and bare forms and rejects a wrong check digit', () {
    expect(cpf.isValid('529.982.247-25'), isTrue);
    expect(cpf.isValid(' 52998224725 '), isTrue);
    expect(cpf.isValid('52998224726'), isFalse);
    expect(cpf.isValid('11111111111'), isFalse);
  });

  test('obfuscates positions 1-3 and 10-11 on request', () {
    expect(cpf.format('52998224725', obfuscate: true), '***.982.247-**');
    expect(cpf.format('52998224725'), '529.982.247-25');
  });

  test('generates values that pass isValid, masked or not', () {
    expect(cpf.isValid(cpf.generate()), isTrue);
    expect(
      cpf.generate(formatted: true),
      matches(RegExp(r'^\d{3}\.\d{3}\.\d{3}-\d{2}$')),
    );
  });

  test(
    'reports the fiscal region and rejects a bad check digit in getInfo',
    () {
      final info = cpf.getInfo('529.982.247-25');
      expect(info.fiscalRegion, '7');
      expect(info.states, isEmpty);
      expect(
        () => cpf.getInfo('52998224726'),
        throwsA(
          isA<cpf.BrasilInterfaceException>()
              .having((e) => e.kind, 'kind', cpf.ErrorKind.invalidCheckDigit)
              .having((e) => e.function, 'function', 'cpf.getInfo'),
        ),
      );
    },
  );

  test('throws invalid_input for a wrong shape', () {
    expect(
      () => cpf.parse('5299822472'),
      throwsA(
        isA<cpf.BrasilInterfaceException>().having(
          (e) => e.kind,
          'kind',
          cpf.ErrorKind.invalidInput,
        ),
      ),
    );
  });
}
