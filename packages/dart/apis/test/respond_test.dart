import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/respond.dart';
import 'package:test/test.dart';

void main() {
  test('an unknown function is a crash', () async {
    expect(await respond('{"fn": "ibge.nope"}'), {
      'crash': 'unknown function: ibge.nope',
    });
  });

  test('a request that is not JSON is a crash', () async {
    expect(await respond('not json'), {'crash': startsWith('FormatException')});
  });

  test('an error names its kind in protocol form', () {
    const e = BrasilInterfaceApiException(
      ErrorKind.invalidArgument,
      'ibge.getCnae',
      'bad',
    );
    expect(e.toString(), contains('invalidArgument'));
  });
}
