import 'package:brasil_interface/src/respond.dart';
import 'package:brasil_interface/suframa.dart' as suframa;
import 'package:test/test.dart';

Matcher _error(suframa.ErrorKind kind, String rule) => throwsA(
  isA<suframa.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('suframa.')),
);

void main() {
  test('isValid answers false, not an error, for a value that is not a string (C-SIG-1)', () {
    expect(respond('{"fn":"suframa.isValid","args":[12345678]}'), {'returns': false});
  });

  test('accepts the worked examples of the check digit (R5)', () {
    expect(suframa.isValid('200123459'), isTrue);
    expect(suframa.isValid('010234560'), isTrue);
    expect(suframa.isValid('600100235'), isTrue);
  });

  test('pads an 8-digit value to 9 (R3) and trims the ends', () {
    expect(suframa.isValid('10234560'), isTrue);
    expect(suframa.isValid(' 200123459\n'), isTrue);
    expect(suframa.isValid('12345678'), isFalse);
  });

  test('rejects a wrong check digit, a 00 prefix and a wrong length', () {
    expect(suframa.isValid('200123450'), isFalse);
    expect(suframa.isValid('001234560'), isFalse);
    expect(suframa.isValid('1234567890'), isFalse);
    expect(suframa.isValid(''), isFalse);
    expect(suframa.isValid('0' * 257), isFalse);
  });

  test('refuses a separator or an inner space (DEC-155)', () {
    expect(suframa.isValid('20.012.345-9'), isFalse);
    expect(suframa.isValid('200 123 459'), isFalse);
  });

  test('format and parse give the 9-digit form, no R5 check', () {
    expect(suframa.format('12345678'), '012345678');
    expect(suframa.parse('12345678'), '012345678');
    expect(suframa.format('200123450'), '200123450');
    expect(
      () => suframa.format('001234560'),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R4'),
    );
    expect(
      () => suframa.parse('001234560'),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R4'),
    );
  });

  test('a symbol breaks R2; a letter, digit or length breaks R1', () {
    expect(
      () => suframa.format('20.012.345-9'),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R2'),
    );
    expect(
      () => suframa.parse('200 123 459'),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R2'),
    );
    expect(
      () => suframa.parse('12345678A'),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R1'),
    );
    expect(
      () => suframa.parse('12345678\u00B2'),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R1'),
    );
    expect(
      () => suframa.parse('\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668'),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R1'),
    );
    expect(
      () => suframa.format('1234567890'),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R1'),
    );
    expect(
      () => suframa.format(''),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R1'),
    );
    expect(
      () => suframa.format('1' * 257),
      _error(suframa.ErrorKind.invalidInput, 'suframa.R1'),
    );
  });

  test('generate gives 9 digits with no 00 prefix that pass isValid', () {
    for (var i = 0; i < 200; i++) {
      final v = suframa.generate();
      expect(v, matches(r'^[0-9]{9}$'));
      expect(v.startsWith('00'), isFalse);
      expect(suframa.isValid(v), isTrue);
    }
  });

  test('the eval adapter answers suframa.generate with a valid value', () {
    final reply = respond('{"fn":"suframa.generate","args":[]}');
    expect(suframa.isValid(reply['returns']! as String), isTrue);
  });
}
