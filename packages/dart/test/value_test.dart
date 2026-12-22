import 'package:brasil_interface/boleto.dart' as boleto;
import 'package:brasil_interface/cpf.dart' as cpf;
import 'package:brasil_interface/date.dart' as date;
import 'package:brasil_interface/municipality.dart' as municipality;
import 'package:brasil_interface/pix_code.dart' as pix_code;
import 'package:brasil_interface/voter_id.dart' as voter_id;
import 'package:test/test.dart';

void main() {
  test('value classes print their name and fields', () {
    const cpfInfo = cpf.CpfInfo(fiscalRegion: '9', states: ['PR', 'SC']);
    expect(cpfInfo.toString(), 'CpfInfo(fiscalRegion: 9, states: [PR, SC])');

    const voterInfo = voter_id.VoterIdInfo(uf: 'SP');
    expect(voterInfo.toString(), 'VoterIdInfo(uf: SP)');

    const holiday = date.Holiday(
      date: '2026-01-01',
      name: 'Confraternização',
      scope: 'BR',
    );
    expect(
      holiday.toString(),
      'Holiday(date: 2026-01-01, name: Confraternização, scope: BR)',
    );

    const municipalityInfo = municipality.MunicipalityInfo(
      code: '3550308',
      name: 'São Paulo',
      uf: 'SP',
    );
    expect(
      municipalityInfo.toString(),
      'MunicipalityInfo(code: 3550308, name: São Paulo, uf: SP)',
    );
  });

  test('Pix code and boleto values print their name', () {
    const input = pix_code.PixCodeInput(
      pixKey: 'chave@exemplo.com.br',
      merchantName: 'LOJA',
      merchantCity: 'SAO PAULO',
    );
    expect(input.toString(), startsWith('PixCodeInput('));

    const info = pix_code.PixCodeInfo(
      pixKey: null,
      url: null,
      description: null,
      amount: '10.50',
      txid: '***',
      merchantName: 'LOJA',
      merchantCity: 'SAO PAULO',
    );
    expect(info.toString(), startsWith('PixCodeInfo(pixKey: null'));

    const slip = boleto.BoletoInfo(
      type: 'bancario',
      bankCode: '001',
      currency: '9',
      dueDate: '2026-12-31',
      amount: '10.00',
      freeField: '000000000',
      segment: null,
      valueType: null,
      reference: null,
      companyId: null,
    );
    expect(slip.toString(), startsWith('BoletoInfo(type: bancario'));
  });
}
