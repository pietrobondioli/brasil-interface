import 'dart:io';

// The BCB SGS calls (Selic, IPCA and CDI) against a local socket and the
// default hosts.
import 'package:brasil_interface_apis/bcb_sgs.dart' as bcb_sgs;
import 'package:brasil_interface_apis/src/errors.dart';
import 'package:test/test.dart';

import 'bcb_support.dart';

void main() {
  group('Selic', () {
    test('series 11, with the value text as the API wrote it', () async {
      final server = await serve(
        body: '[{"data":"02/01/2024","valor":"0.043739"}]',
      );
      final points = await bcb_sgs.selic(
        '2024-01-02',
        '2024-01-02',
        baseUrl: server.url.toString(),
      );
      expect(points.single.date, '2024-01-02');
      expect(points.single.value, '0.043739');
      const target =
          '/dados/serie/bcdata.sgs.11/dados?formato=json'
          '&dataInicial=02/01/2024&dataFinal=02/01/2024';
      expect(server.targets, [target]);
    });

    test('its errors name bcbSgs.selic', () async {
      final server = await serve(body: '[]');
      final order = await failure(
        bcb_sgs.selic(
          '2024-01-05',
          '2024-01-02',
          baseUrl: server.url.toString(),
        ),
      );
      expect(order.function, 'bcbSgs.selic');
      expect(order.kind, ErrorKind.invalidArgument);

      final day = await failure(
        bcb_sgs.selic(
          '2024-02-30',
          '2024-03-31',
          baseUrl: server.url.toString(),
        ),
      );
      expect(day.function, 'bcbSgs.selic');
      expect(day.kind, ErrorKind.invalidInput);
      expect(server.targets, isEmpty);
    });

    test('the default host is api.bcb.gov.br', () async {
      final stub = Refusing();
      await failure(
        HttpOverrides.runZoned(
          () => bcb_sgs.selic('2024-01-02', '2024-01-02'),
          createHttpClient: (_) => stub,
        ),
      );
      expect(
        stub.urls.first.toString(),
        startsWith('https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados'),
      );
    });
  });

  group('IPCA and CDI', () {
    test('ipca reads series 433 and keeps the value text', () async {
      final server = await serve(
        body:
            '[{"data":"01/01/2024","valor":"0.42"},'
            '{"data":"01/02/2024","valor":"0.83"}]',
      );
      final points = await bcb_sgs.ipca(
        '2024-01-01',
        '2024-02-29',
        baseUrl: server.url.toString(),
      );
      expect(points.map((p) => (p.date, p.value)), [
        ('2024-01-01', '0.42'),
        ('2024-02-01', '0.83'),
      ]);
      const target =
          '/dados/serie/bcdata.sgs.433/dados?formato=json'
          '&dataInicial=01/01/2024&dataFinal=29/02/2024';
      expect(server.targets, [target]);
    });

    test('cdi reads series 12 and keeps the value text', () async {
      final server = await serve(
        body: '[{"data":"02/01/2024","valor":"0.043739"}]',
      );
      final points = await bcb_sgs.cdi(
        '2024-01-02',
        '2024-01-02',
        baseUrl: server.url.toString(),
      );
      expect(points.single.date, '2024-01-02');
      expect(points.single.value, '0.043739');
      const target =
          '/dados/serie/bcdata.sgs.12/dados?formato=json'
          '&dataInicial=02/01/2024&dataFinal=02/01/2024';
      expect(server.targets, [target]);
    });

    test('their errors name bcbSgs.ipca and bcbSgs.cdi', () async {
      final server = await serve(body: '[]');
      final ipcaOrder = await failure(
        bcb_sgs.ipca(
          '2024-01-05',
          '2024-01-02',
          baseUrl: server.url.toString(),
        ),
      );
      expect(ipcaOrder.function, 'bcbSgs.ipca');
      expect(ipcaOrder.kind, ErrorKind.invalidArgument);

      final cdiDay = await failure(
        bcb_sgs.cdi('2024-02-30', '2024-03-31', baseUrl: server.url.toString()),
      );
      expect(cdiDay.function, 'bcbSgs.cdi');
      expect(cdiDay.kind, ErrorKind.invalidInput);
      expect(server.targets, isEmpty);
    });

    test('the default host is api.bcb.gov.br', () async {
      final stub = Refusing();
      await failure(
        HttpOverrides.runZoned(
          () => bcb_sgs.ipca('2024-01-02', '2024-01-02'),
          createHttpClient: (_) => stub,
        ),
      );
      expect(
        stub.urls.first.toString(),
        startsWith('https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados'),
      );

      final cdiStub = Refusing();
      await failure(
        HttpOverrides.runZoned(
          () => bcb_sgs.cdi('2024-01-02', '2024-01-02'),
          createHttpClient: (_) => cdiStub,
        ),
      );
      expect(
        cdiStub.urls.first.toString(),
        startsWith('https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados'),
      );
    });
  });
}
