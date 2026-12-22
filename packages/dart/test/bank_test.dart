import 'package:brasil_interface/bank.dart' as bank;
import 'package:test/test.dart';

void main() {
  test('finds a participant by its clearing code after trimming', () {
    final found = bank.getByCode(' 001 ');
    expect(found?.ispb, '00000000');
    expect(found?.shortName, 'BCO DO BRASIL S.A.');
    expect(found?.participatesInCompe, isTrue);
    expect(bank.getByCode('104')?.shortName, 'CAIXA ECONOMICA FEDERAL');
  });

  test('finds a participant by its ISPB, with no code as null', () {
    expect(bank.getByIspb('00000000')?.code, '001');
    final bacen = bank.getByIspb('00038166');
    expect(bacen?.shortName, 'Bacen');
    expect(bacen?.code, isNull);
    expect(bacen?.participatesInCompe, isFalse);
    expect(bank.getByIspb(' 28719664 ')?.shortName, 'Balcão B3');
  });

  test('an absent or malformed code is null', () {
    for (final key in ['000', '0', '01', 'n/a', '', '１２３', '0' * 257]) {
      expect(bank.getByCode(key), isNull, reason: key);
    }
  });

  test('an absent or malformed ISPB is null', () {
    for (final key in ['99999999', '0000000', '0000000a', '']) {
      expect(bank.getByIspb(key), isNull, reason: key);
    }
  });

  test('list gives 474 participants in ascending ISPB order', () {
    final everyone = bank.list();
    expect(everyone, hasLength(474));
    expect(everyone.first.ispb, '00000000');
    final ispbs = everyone.map((b) => b.ispb).toList();
    expect(ispbs, orderedEquals([...ispbs]..sort()));
  });
}
