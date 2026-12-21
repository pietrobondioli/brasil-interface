<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\PixCode;
use BrasilInterface\PixCodeInput;
use PHPUnit\Framework\TestCase;

final class PixCodeTest extends TestCase
{
    private const KEY = '123e4567-e12b-12d1-a456-426655440000';
    private const STATIC = '00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***63041D3D';

    public function testBuildMatchesTheSpecPayloads(): void
    {
        self::assertSame(self::STATIC, PixCode::build(new PixCodeInput(pixKey: self::KEY, merchantName: 'Fulano de Tal', merchantCity: 'BRASILIA')));
        self::assertSame(
            '00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865406123.455802BR5913Fulano de Tal6008BRASILIA62070503***6304A5A2',
            PixCode::build(new PixCodeInput(pixKey: self::KEY, merchantName: 'Fulano de Tal', merchantCity: 'BRASILIA', amount: '123.45')),
        );
        self::assertSame(
            '00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR5913Fulano de Tal6008BRASILIA62090505RP12363040988',
            PixCode::build(new PixCodeInput(pixKey: self::KEY, merchantName: 'Fulano de Tal', merchantCity: 'BRASILIA', txid: 'RP123')),
        );
    }

    public function testBuildWithDescriptionReadsBack(): void
    {
        $code = PixCode::build(new PixCodeInput(pixKey: self::KEY, merchantName: 'Fulano de Tal', merchantCity: 'BRASILIA', description: 'Mensalidade'));
        self::assertTrue(PixCode::isValid($code));
        $info = PixCode::getInfo($code);
        self::assertSame(self::KEY, $info->pixKey);
        self::assertSame('Mensalidade', $info->description);
        self::assertNull($info->amount);
        self::assertSame('***', $info->txid);
    }

    public function testBuildRejectsFieldsOutsideTheirRules(): void
    {
        $base = ['pixKey' => self::KEY, 'merchantName' => 'Fulano', 'merchantCity' => 'BRASILIA'];
        $bad = [
            ['pixKey' => 'chave com espaco'],
            ['merchantName' => ''],
            ['merchantName' => str_repeat('A', 26)],
            ['merchantCity' => str_repeat('A', 16)],
            ['amount' => '1.234'],
            ['txid' => 'RP-123'],
            ['description' => str_repeat('d', 73)],
        ];
        foreach ($bad as $override) {
            $this->expectKind(ErrorKind::InvalidArgument, fn() => PixCode::build(new PixCodeInput(...array_merge($base, $override))));
        }
    }

    public function testBuildRejectsATemplateOverTheLengthLimit(): void
    {
        $fields = new PixCodeInput(pixKey: str_repeat('k', 77), merchantName: 'Fulano', merchantCity: 'BRASILIA', description: str_repeat('d', 72));
        try {
            PixCode::build($fields);
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidArgument, $e->kind);
            self::assertSame('description', $e->field);
        }
    }

    public function testReadsTheSpecPayloads(): void
    {
        self::assertTrue(PixCode::isValid(self::STATIC));
        $url = '00020101021226700014br.gov.bcb.pix2548pix.example.com/8b3da2f39a4140d1a91abd93113bd4415204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***630464E4';
        $info = PixCode::getInfo($url);
        self::assertNull($info->pixKey);
        self::assertSame('pix.example.com/8b3da2f39a4140d1a91abd93113bd441', $info->url);
        self::assertSame('***', $info->txid);
    }

    public function testCrcMismatchIsCheckDigitNotShape(): void
    {
        $wrong = substr_replace(self::STATIC, 'E', -1, 1);
        self::assertFalse(PixCode::isValid($wrong));
        $this->expectKind(ErrorKind::InvalidCheckDigit, fn() => PixCode::getInfo($wrong));
    }

    public function testNonStringsAndBadPrintableAreShapeErrors(): void
    {
        self::assertFalse(PixCode::isValid(42));
        self::assertFalse(PixCode::isValid("\xff"));
        $this->expectKind(ErrorKind::InvalidInput, fn() => PixCode::getInfo("\xff"));
        $this->expectKind(ErrorKind::InvalidInput, fn() => PixCode::getInfo(42));
        $this->expectKind(ErrorKind::InvalidInput, fn() => PixCode::getInfo(self::STATIC . "\x01"));
        $this->expectKind(ErrorKind::InvalidInput, fn() => PixCode::getInfo(str_repeat('A', 513)));
    }

    /** Shape failures come before the CRC, so these payloads need no real CRC. */
    public function testLayoutAndRootRuleFailures(): void
    {
        $template = self::tlv('00', 'br.gov.bcb.pix') . self::tlv('01', self::KEY);
        $root = [
            '00' => '01', '26' => $template, '52' => '0000', '53' => '986', '58' => 'BR',
            '59' => 'Fulano', '60' => 'BRASILIA', '62' => self::tlv('05', '***'),
        ];
        $crc = '6304' . '0000';
        $cases = [
            'no crc field' => self::payloadOf($root),
            'repeated id' => self::payloadOf($root) . self::tlv('58', 'BR') . $crc,
            'bad head' => self::payloadOf($root) . '5x03ABC' . $crc,
            'length past the end' => self::payloadOf($root) . $crc . '9999',
            'version not 01' => self::payloadOf(array_replace($root, ['00' => '02'])) . $crc,
            'country not BR' => self::payloadOf(array_replace($root, ['58' => 'AR'])) . $crc,
            'bad amount' => self::payloadOf(array_replace($root, ['54' => 'x'])) . $crc,
            'currency not 986' => self::payloadOf(array_replace($root, ['53' => '840'])) . $crc,
            'merchant name over 25' => self::payloadOf(array_replace($root, ['59' => str_repeat('N', 26)])) . $crc,
            'merchant city over 15' => self::payloadOf(array_replace($root, ['60' => str_repeat('C', 16)])) . $crc,
            'empty purpose field 61' => self::payloadOf(array_replace($root, ['61' => ''])) . $crc,
            'crc lowercase' => self::payloadOf($root) . '63046d3d',
            'root without 52' => self::payloadOf(array_diff_key($root, ['52' => ''])) . $crc,
            'txid empty' => self::payloadOf(array_replace($root, ['62' => self::tlv('05', '')])) . $crc,
            'txid missing' => self::payloadOf(array_replace($root, ['62' => self::tlv('07', 'x')])) . $crc,
            'no pix template' => self::payloadOf(array_diff_key($root, ['26' => ''])) . $crc,
            'template without id 00' => self::payloadOf(array_replace($root, ['26' => self::tlv('01', self::KEY)])) . $crc,
            'template with no key or url' => self::payloadOf(array_replace($root, ['26' => self::tlv('00', 'br.gov.bcb.pix')])) . $crc,
            'empty pix key' => self::payloadOf(array_replace($root, ['26' => self::tlv('00', 'br.gov.bcb.pix') . self::tlv('01', '')])) . $crc,
            'url with a scheme' => self::payloadOf(array_replace($root, ['26' => self::tlv('00', 'br.gov.bcb.pix') . self::tlv('25', 'https://x.example')])) . $crc,
            'two pix templates' => self::payloadOf(array_replace($root, ['27' => $template])) . $crc,
        ];
        foreach ($cases as $name => $payload) {
            $this->expectKind(ErrorKind::InvalidInput, fn() => PixCode::getInfo($payload), $name);
        }
    }

    public function testOtherTemplatesAreIgnored(): void
    {
        $fields = [
            '00' => '01',
            '26' => self::tlv('00', 'br.gov.bcb.pix') . self::tlv('01', self::KEY),
            '27' => self::tlv('00', 'BR.COM.OUTRO') . self::tlv('01', 'x'),
            '52' => '0000', '53' => '986', '58' => 'BR', '59' => 'Fulano', '60' => 'BRASILIA',
            '62' => self::tlv('05', '***'),
        ];
        self::assertSame(self::KEY, PixCode::getInfo(self::withCrc(self::payloadOf($fields)))->pixKey);
    }

    /** The payload with its CRC field computed the way the library does (pixCode.R9). */
    private static function withCrc(string $body): string
    {
        $crc = (new \ReflectionMethod(PixCode::class, 'crc16'))->invoke(null, $body . '6304');

        return $body . '6304' . (is_string($crc) ? $crc : self::fail('crc16 is not a string'));
    }

    private static function tlv(string $id, string $value): string
    {
        return $id . str_pad((string) strlen($value), 2, '0', STR_PAD_LEFT) . $value;
    }

    /** @param array<array-key, string> $fields */
    private static function payloadOf(array $fields): string
    {
        $out = '';
        foreach ($fields as $id => $value) {
            $out .= self::tlv((string) $id, $value);
        }

        return $out;
    }

    private function expectKind(ErrorKind $kind, \Closure $call, string $case = ''): void
    {
        try {
            $call();
            self::fail("expected {$kind->value} {$case}");
        } catch (BrasilInterfaceException $e) {
            self::assertSame($kind, $e->kind, $case);
        }
    }
}
