import 'dart:io';

// The BCB PTAX and Focus calls against a local socket and the default hosts:
// the argument checks that run before any request, the rows and their shapes,
// and the errors.
import 'package:brasil_interface_apis/bcb_focus.dart' as bcb_focus;
import 'package:brasil_interface_apis/bcb_ptax.dart' as bcb_ptax;
import 'package:brasil_interface_apis/src/errors.dart';
import 'package:test/test.dart';

import 'bcb_support.dart';

const _closing = '''
{"cotacaoCompra":4.9931,"cotacaoVenda":4.9937,
"dataHoraCotacao":"2024-03-15 15:16:04.201",
"tipoBoletim":"Fechamento PTAX"}''';
const _ptaxPath =
    '/olinda/servico/PTAX/versao/v1/odata/'
    'CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)'
    r"?@moeda='USD'&@dataCotacao='03-15-2024'&$format=json";
const _row =
    '{"Indicador":"IPCA","IndicadorDetalhe":null,"Data":"2026-12-18",'
    '"DataReferencia":"2030","Media":13.50,"Mediana":13.0,'
    '"DesvioPadrao":0.5804,"Minimo":3.0,"Maximo":6.78,'
    '"numeroRespondentes":118,"baseCalculo":0}';

/// The Focus request target for an already percent-encoded OData literal.
String _focusPath(String literal) =>
    '/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais'
    '?\$filter=Indicador%20eq%20%27$literal%27'
    r'&$orderby=Data%20desc,DataReferencia%20desc&$format=json';

void main() {
  group('PTAX', () {
    test('the closing bulletin gives the rate', () async {
      const abertura = '{"tipoBoletim":"Abertura","dataHoraCotacao":"x"}';
      final server = await serve(body: '{"value":[$abertura,$_closing]}');
      final rate = await bcb_ptax.getRate(
        ' usd ',
        '2024-03-15',
        baseUrl: server.url.toString(),
      );
      expect(rate!.date, '2024-03-15');
      expect(rate.currency, 'USD');
      expect(rate.buy, '4.9931');
      expect(rate.sell, '4.9937');
      expect(rate.toString(), contains('currency: USD'));
      expect(server.targets, [_ptaxPath]);
    });

    test('the latest closing bulletin wins, zeros dropped', () async {
      const earlier = '''
{"cotacaoCompra":13.50,"cotacaoVenda":13.0,
"dataHoraCotacao":"2024-03-15 09:00:00.000",
"tipoBoletim":"Fechamento PTAX"}''';
      final both = await serve(body: '{"value":[$_closing,$earlier]}');
      final rate = await bcb_ptax.getRate(
        'USD',
        '2024-03-15',
        baseUrl: both.url.toString(),
      );
      expect(rate!.buy, '4.9931');

      final alone = await serve(body: '{"value":[$earlier]}');
      final low = await bcb_ptax.getRate(
        'USD',
        '2024-03-15',
        baseUrl: alone.url.toString(),
      );
      expect(low!.buy, '13.5');
      expect(low.sell, '13');
    });

    test('a reply without a closing bulletin is none', () async {
      final server = await serve(
        body:
            '{"value":[{"tipoBoletim":"Intermediario","dataHoraCotacao":"x"}]}',
      );
      expect(
        await bcb_ptax.getRate(
          'USD',
          '2024-03-15',
          baseUrl: server.url.toString(),
        ),
        isNull,
      );
    });

    test(
      'a currency that is not three ASCII letters is invalid_argument',
      () async {
        final server = await serve();
        for (final bad in ['', 'US', 'US D', 'U1D', 'USDX']) {
          final e = await failure(
            bcb_ptax.getRate(bad, '2024-03-15', baseUrl: server.url.toString()),
          );
          expect(e.kind, ErrorKind.invalidArgument, reason: bad);
          expect(e.field, 'currency');
        }
        expect(server.targets, isEmpty);
      },
    );

    test(
      'a currency over 256 code points is invalid_argument (bcbPtax.R1)',
      () async {
        final server = await serve();
        final e = await failure(
          bcb_ptax.getRate(
            'A' * 257,
            '2024-03-15',
            baseUrl: server.url.toString(),
          ),
        );
        expect(e.kind, ErrorKind.invalidArgument);
        expect(e.rule, 'bcbPtax.R1');
        expect(e.field, 'currency');
        expect(server.targets, isEmpty);
      },
    );

    test('a currency with a lone surrogate is invalid_input', () async {
      final server = await serve();
      final e = await failure(
        bcb_ptax.getRate(
          'U\uD800D',
          '2024-03-15',
          baseUrl: server.url.toString(),
        ),
      );
      expect(e.kind, ErrorKind.invalidInput);
      expect(e.field, 'currency');
      expect(server.targets, isEmpty);
    });

    test(
      'a date that does not exist is invalid_input, naming the date',
      () async {
        final server = await serve();
        for (final bad in ['2024-02-30', '2024-3-15']) {
          final e = await failure(
            bcb_ptax.getRate('USD', bad, baseUrl: server.url.toString()),
          );
          expect(e.kind, ErrorKind.invalidInput);
          expect(e.field, 'date');
        }
        expect(server.targets, isEmpty);
      },
    );

    test('a bad timeout is checked before the arguments', () async {
      final e = await failure(
        bcb_ptax.getRate('USD', '2024-02-30', timeout: Duration.zero),
      );
      expect(e.kind, ErrorKind.invalidArgument);
      expect(e.field, 'timeout');
    });

    test('a reply outside the shape is upstream', () async {
      const pre = '{"value":[{"tipoBoletim":"Fechamento PTAX",';
      for (final body in [
        '{}',
        '{"value":5}',
        '{"value":[5]}',
        '$pre"dataHoraCotacao":7,"cotacaoCompra":1}]}',
        '$pre"dataHoraCotacao":"x","cotacaoCompra":1}]}',
        '$pre"dataHoraCotacao":"x","cotacaoCompra":1,"cotacaoVenda":1e-07}]}',
      ]) {
        final server = await serve(body: body);
        final e = await failure(
          bcb_ptax.getRate('USD', '2024-03-15', baseUrl: server.url.toString()),
        );
        expect(e.kind, ErrorKind.upstream, reason: body);
      }
    });

    test('a 404 is not_found, not none', () async {
      final server = await serve(status: 404, body: 'nao existe');
      final e = await failure(
        bcb_ptax.getRate('USD', '2024-03-15', baseUrl: server.url.toString()),
      );
      expect(e.kind, ErrorKind.notFound);
    });

    test('the default host is olinda.bcb.gov.br', () async {
      final stub = Refusing();
      final e = await failure(
        HttpOverrides.runZoned(
          () => bcb_ptax.getRate('USD', '2024-03-15'),
          createHttpClient: (_) => stub,
        ),
      );
      expect(e.kind, ErrorKind.network);
      expect(
        stub.urls.first.toString(),
        startsWith('https://olinda.bcb.gov.br/olinda/servico/PTAX/'),
      );
    });
  });

  group('Focus', () {
    test('every row keeps its decimal text and its nulls', () async {
      final server = await serve(body: '{"value":[$_row]}');
      final rows = await bcb_focus.getExpectations(
        'IPCA',
        baseUrl: server.url.toString(),
      );
      expect(rows, hasLength(1));
      final row = rows.single;
      expect(row.indicator, 'IPCA');
      expect(row.detail, isNull);
      expect(row.surveyDate, '2026-12-18');
      expect(row.referenceYear, '2030');
      expect(row.mean, '13.5');
      expect(row.median, '13');
      expect(row.standardDeviation, '0.5804');
      expect(row.min, '3');
      expect(row.max, '6.78');
      expect(row.respondents, 118);
      expect(row.baseCount, 0);
      expect(row.toString(), contains('indicator: IPCA'));
    });

    test('null minimum, maximum and respondents are none', () async {
      final row = _row
          .replaceFirst('"Minimo":3.0', '"Minimo":null')
          .replaceFirst('"Maximo":6.78', '"Maximo":null')
          .replaceFirst(
            '"numeroRespondentes":118',
            '"numeroRespondentes":null',
          );
      final server = await serve(body: '{"value":[$row]}');
      final found = (await bcb_focus.getExpectations(
        'IPCA',
        baseUrl: server.url.toString(),
      )).single;
      expect(found.min, isNull);
      expect(found.max, isNull);
      expect(found.respondents, isNull);
    });

    test('the detail text is kept', () async {
      final row = _row.replaceFirst(
        '"IndicadorDetalhe":null',
        '"IndicadorDetalhe":"Taxa"',
      );
      final server = await serve(body: '{"value":[$row]}');
      final found = (await bcb_focus.getExpectations(
        'IPCA',
        baseUrl: server.url.toString(),
      )).single;
      expect(found.detail, 'Taxa');
    });

    test('an indicator with no rows is an empty list', () async {
      final server = await serve();
      expect(
        await bcb_focus.getExpectations('XYZ', baseUrl: server.url.toString()),
        isEmpty,
      );
    });

    test(
      'the indicator is sent as an OData literal, percent-encoded',
      () async {
        final server = await serve();
        await bcb_focus.getExpectations(
          "  IPCA'X \u00e9 ",
          baseUrl: server.url.toString(),
        );
        await bcb_focus.getExpectations(
          'A-._~',
          baseUrl: server.url.toString(),
        );
        expect(server.targets, [
          _focusPath('IPCA%27%27X%20%C3%A9'),
          _focusPath('A-._~'),
        ]);
      },
    );

    test('an indicator that is empty after trim is invalid_argument', () async {
      final server = await serve();
      for (final bad in ['', '  \u0085\u3000  ']) {
        final e = await failure(
          bcb_focus.getExpectations(bad, baseUrl: server.url.toString()),
        );
        expect(e.kind, ErrorKind.invalidArgument, reason: bad);
        expect(e.field, 'indicator');
      }
      expect(server.targets, isEmpty);
    });

    test(
      'an indicator over 256 code points is invalid_argument (bcbFocus.R1)',
      () async {
        final server = await serve();
        final e = await failure(
          bcb_focus.getExpectations('x' * 257, baseUrl: server.url.toString()),
        );
        expect(e.kind, ErrorKind.invalidArgument);
        expect(e.rule, 'bcbFocus.R1');
        expect(e.field, 'indicator');
        expect(server.targets, isEmpty);
      },
    );

    test('an indicator with a lone surrogate is invalid_input', () async {
      final server = await serve();
      final e = await failure(
        bcb_focus.getExpectations('IPCA\uD800', baseUrl: server.url.toString()),
      );
      expect(e.kind, ErrorKind.invalidInput);
      expect(e.field, 'indicator');
      expect(server.targets, isEmpty);
    });

    test('a row of another shape is upstream', () async {
      final cases = <String>[
        _row.replaceFirst('"2026-12-18"', '"2026-02-30"'),
        _row.replaceFirst('"2026-12-18"', '"2026-1-05"'),
        _row.replaceFirst('"Indicador":"IPCA"', '"Indicador":null'),
        _row.replaceFirst('"IndicadorDetalhe":null', '"IndicadorDetalhe":5'),
        _row.replaceFirst(
          '"numeroRespondentes":118',
          '"numeroRespondentes":1.5',
        ),
        _row.replaceFirst('"baseCalculo":0', '"baseCalculo":"10"'),
        _row.replaceFirst('"baseCalculo":0', '"baseCalculo":null'),
        _row.replaceFirst('"Media":13.50', '"Media":1e-07'),
        _row.replaceFirst('"Media":13.50', '"Media":"13.5"'),
        _row.replaceFirst(',"Minimo":3.0', ''),
        _row.replaceFirst(',"baseCalculo":0', ''),
        _row.replaceFirst(',"IndicadorDetalhe":null', ''),
      ];
      for (final row in cases) {
        final server = await serve(body: '{"value":[$row]}');
        final e = await failure(
          bcb_focus.getExpectations('IPCA', baseUrl: server.url.toString()),
        );
        expect(e.kind, ErrorKind.upstream, reason: row);
      }
    });

    test('a reply without a value list is upstream', () async {
      for (final body in [
        '{}',
        '{"value":5}',
        '{"value":[5]}',
        'fora do formato',
      ]) {
        final server = await serve(body: body);
        final e = await failure(
          bcb_focus.getExpectations('IPCA', baseUrl: server.url.toString()),
        );
        expect(e.kind, ErrorKind.upstream, reason: body);
      }
    });

    test('a 404 is not_found', () async {
      final server = await serve(status: 404, body: '{"erro":"nao existe"}');
      final e = await failure(
        bcb_focus.getExpectations('IPCA', baseUrl: server.url.toString()),
      );
      expect(e.kind, ErrorKind.notFound);
    });

    test('the default host is olinda.bcb.gov.br', () async {
      final stub = Refusing();
      await failure(
        HttpOverrides.runZoned(
          () => bcb_focus.getExpectations('IPCA'),
          createHttpClient: (_) => stub,
        ),
      );
      expect(
        stub.urls.first.toString(),
        startsWith('https://olinda.bcb.gov.br/olinda/servico/Expectativas/'),
      );
    });
  });
}
