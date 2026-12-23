import 'package:brasil_interface/cst_ibs_cbs.dart' as cst_ibs_cbs;
import 'package:test/test.dart';

void main() {
  test('accepts three digits with spaces at any place and at the ends', () {
    expect(cst_ibs_cbs.isValid('830'), isTrue);
    expect(cst_ibs_cbs.isValid(' 410 '), isTrue);
    expect(cst_ibs_cbs.isValid('4 10'), isTrue);
  });

  test('rejects a code not on the page, a wrong length and a letter O', () {
    expect(cst_ibs_cbs.isValid('001'), isFalse);
    expect(cst_ibs_cbs.isValid('00'), isFalse);
    expect(cst_ibs_cbs.isValid('0000'), isFalse);
    expect(cst_ibs_cbs.isValid('41O'), isFalse);
    expect(cst_ibs_cbs.isValid(''), isFalse);
  });

  test('returns the record of a code, and null for an unknown one', () {
    final info = cst_ibs_cbs.get('410');
    expect(info?.code, '410');
    expect(info?.description, 'Imunidade e não incidência');
    expect(info?.validFrom, '2025-05-01');
    expect(info?.validUntil, isNull);
    expect(cst_ibs_cbs.get('001'), isNull);
    expect(cst_ibs_cbs.get(''), isNull);
  });
}
