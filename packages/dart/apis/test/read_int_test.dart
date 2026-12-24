import 'package:brasil_interface_apis/src/generated/registry.dart';
import 'package:test/test.dart';

void main() {
  test('a JSON value that is not a whole number reads as -1 (DEC-336)', () {
    expect(readInt(1.5), -1);
    expect(readInt('7'), -1);
    expect(readInt(null), -1);
    expect(readInt(7.0), 7);
  });
}
