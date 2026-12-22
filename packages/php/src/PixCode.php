<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Normalise;

/**
 * Pix static payload codes, the BR Code text (pixCode.R1 to pixCode.R35). Field IDs are text: "26" is a
 * key of an array only through the array's own key rules, so IDs are compared as strings.
 *
 * Text arguments are `mixed` on purpose: a value that is not a string is not valid, never a `\TypeError` (C-NORM-1).
 */
final class PixCode
{
    private const MAX_CHARS = 512; // R1, instead of the 256 of C-NORM-8
    private const GUI = 'br.gov.bcb.pix';
    private const NO_TXID = '***';
    private const MAX_TEMPLATE = 99; // R16: a length has two digits
    private const CRC_LENGTH = 4;
    private const PRINTABLE = '/\A[ -~]+\z/'; // R2
    private const FIELD = '/\A[0-9]{4}\z/';
    private const AMOUNT = '/\A(?=.{1,13}\z)(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?\z/'; // R21, R22

    /** What each root field must match when it is there (R6, R8, R10, R23 to R27). */
    private const ROOT = [
        '00' => '/\A01\z/',
        '01' => '/\A.{2}\z/',
        '52' => '/\A[0-9]{4}\z/',
        '53' => '/\A986\z/',
        '54' => self::AMOUNT,
        '58' => '/\ABR\z/',
        '59' => '/\A.{1,25}\z/',
        '60' => '/\A.{1,15}\z/',
        '61' => '/\A./',
        '62' => '/\A.{0,29}\z/',
        '63' => '/\A[0-9A-F]{4}\z/',
    ];
    private const REQUIRED = ['00', '52', '53', '58', '59', '60', '62']; // R7; 63 is read apart, being last

    /** What each field of the Pix template must match when it is there (R14, R15, R17). */
    private const PIX = [
        '01' => '/\A.{1,77}\z/',
        '02' => '/\A.{1,72}\z/',
        '25' => '/\A(?![A-Za-z][A-Za-z0-9+.\-]*:\/\/).{1,77}\z/',
    ];

    /** What each field of build() must match (R20 to R22, R24, R25, R33, R34). Null is allowed for the optional ones. */
    private const INPUT = [
        'pixKey' => '/\A[!-~]{1,77}\z/',
        'merchantName' => '/\A[ -~]{1,25}\z/',
        'merchantCity' => '/\A[ -~]{1,15}\z/',
        'amount' => self::AMOUNT,
        'txid' => '/\A(?:\*{3}|[A-Za-z0-9]{1,25})\z/',
        'description' => '/\A[ -~]{1,72}\z/',
    ];

    /**
     * Whether the payload is a Pix code whose CRC matches (pixCode.R30).
     */
    public static function isValid(string $value): bool
    {
        $reading = self::read($value);

        return $reading !== null && $reading[1];
    }

    /**
     * The fields of a Pix code whose shape and CRC are right (pixCode.R30).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not a Pix code
     * @throws BrasilInterfaceException invalid_check_digit when the CRC does not match
     */
    public static function getInfo(string $value): PixCodeInfo
    {
        $fn = 'pixCode.getInfo';
        $reading = self::read($value);
        if ($reading === null) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is not a Pix code", rule: 'pixCode.R3');
        }
        if (!$reading[1]) {
            throw new BrasilInterfaceException(ErrorKind::InvalidCheckDigit, $fn, "{$fn}: the CRC does not match", rule: 'pixCode.R30');
        }

        return $reading[0];
    }

    /**
     * A static code (pixCode.R31, R32). Nothing is trimmed, cut or changed (R34).
     *
     * @throws BrasilInterfaceException invalid_argument when a field is bad or the code is too long
     */
    public static function build(PixCodeInput $fields): string
    {
        self::checkFields($fields);
        $pix = self::tlv('00', self::GUI) . self::tlv('01', $fields->pixKey)
            . ($fields->description === null ? '' : self::tlv('02', $fields->description));
        if (\strlen($pix) > self::MAX_TEMPLATE) {
            throw BrasilInterfaceException::badArgument('pixCode.build', 'description', 'pixCode.R34', 'bad description');
        }
        $body = \implode('', [
            self::tlv('00', '01'),
            self::tlv('26', $pix),
            self::tlv('52', '0000'),
            self::tlv('53', '986'),
            $fields->amount === null ? '' : self::tlv('54', $fields->amount),
            self::tlv('58', 'BR'),
            self::tlv('59', $fields->merchantName),
            self::tlv('60', $fields->merchantCity),
            self::tlv('62', self::tlv('05', $fields->txid ?? self::NO_TXID)),
            '6304',
        ]);

        return $body . self::crc16($body);
    }

    /**
     * The info of a payload that passed every shape rule, and whether its CRC matches; null on a shape failure.
     *
     * @return array{PixCodeInfo, bool}|null
     */
    private static function read(string $value): ?array
    {
        $text = Normalise::trimmed($value);
        if (\strlen($text) > self::MAX_CHARS || \preg_match(self::PRINTABLE, $text) !== 1) {
            return null;
        }
        $root = self::fieldsOf($text);
        if ($root === null || (string) \array_key_last($root) !== '63' || !self::fieldsMatch($root, self::ROOT)) {
            return null;
        }
        foreach (self::REQUIRED as $id) {
            if (!\array_key_exists($id, $root)) {
                return null;
            }
        }
        $txid = (self::fieldsOf($root['62']) ?? [])['05'] ?? '';
        $pix = self::pixTemplate($root);
        if (
            $txid === ''
            || $pix === null
            || !(\array_key_exists('01', $pix) || \array_key_exists('25', $pix))
            || !self::fieldsMatch($pix, self::PIX)
        ) {
            return null;
        }
        $info = new PixCodeInfo(
            pixKey: $pix['01'] ?? null,
            url: $pix['25'] ?? null,
            description: $pix['02'] ?? null,
            amount: $root['54'] ?? null,
            txid: $txid,
            merchantName: $root['59'],
            merchantCity: $root['60'],
        );

        return [$info, self::crc16(\substr($text, 0, -self::CRC_LENGTH)) === \substr($text, -self::CRC_LENGTH)];
    }

    /**
     * The fields of a payload or template by ID, in order; null on a bad layout or a repeated ID.
     *
     * @return array<array-key, string>|null
     */
    private static function fieldsOf(string $text): ?array
    {
        $fields = [];
        $at = 0;
        while ($at < \strlen($text)) {
            $start = $at + 4;
            $head = \substr($text, $at, 4);
            $id = \substr($head, 0, 2);
            $at = $start + (int) \substr($head, 2);
            if (\preg_match(self::FIELD, $head) !== 1 || $at > \strlen($text) || \array_key_exists($id, $fields)) {
                return null;
            }
            $fields[$id] = \substr($text, $start, $at - $start);
        }

        return $fields;
    }

    /**
     * Every field the rules name matches its rule, when it is there.
     *
     * @param array<array-key, string> $fields
     * @param array<array-key, string> $rules
     */
    private static function fieldsMatch(array $fields, array $rules): bool
    {
        foreach ($rules as $id => $rule) {
            if (\array_key_exists($id, $fields) && \preg_match($rule, $fields[$id]) !== 1) {
                return false;
            }
        }

        return true;
    }

    /**
     * The one Pix template among fields 26 to 51 (pixCode.R11, R12), or null. Every one of them needs a GUI.
     *
     * @param array<array-key, string> $root
     * @return array<array-key, string>|null
     */
    private static function pixTemplate(array $root): ?array
    {
        $pix = [];
        foreach ($root as $id => $value) {
            if (\strcmp((string) $id, '26') < 0 || \strcmp((string) $id, '51') > 0) {
                continue;
            }
            $template = self::fieldsOf($value);
            if ($template === null || !\array_key_exists('00', $template)) {
                return null;
            }
            if (\strtolower($template['00']) === self::GUI) {
                $pix[] = $template;
            }
        }

        return \count($pix) === 1 ? $pix[0] : null;
    }

    /** Every field of build() keeps its rule, and a null optional field is absent (pixCode.R34). */
    private static function checkFields(PixCodeInput $fields): void
    {
        $values = [
            'pixKey' => $fields->pixKey,
            'merchantName' => $fields->merchantName,
            'merchantCity' => $fields->merchantCity,
            'amount' => $fields->amount,
            'txid' => $fields->txid,
            'description' => $fields->description,
        ];
        foreach (self::INPUT as $name => $rule) {
            $value = $values[$name];
            if ($value !== null && \preg_match($rule, $value) !== 1) {
                throw BrasilInterfaceException::badArgument('pixCode.build', $name, 'pixCode.R34', "bad {$name}");
            }
        }
    }

    /** CRC-16/CCITT-FALSE of ASCII text, as four upper-case hex digits (pixCode.R9). */
    private static function crc16(string $text): string
    {
        $crc = 0xFFFF;
        foreach (\str_split($text) as $c) {
            $crc ^= \ord($c) << 8;
            for ($bit = 0; $bit < 8; $bit++) {
                $crc = ($crc << 1) ^ ($crc >= 0x8000 ? 0x11021 : 0);
            }
        }

        return \str_pad(\strtoupper(\dechex($crc)), self::CRC_LENGTH, '0', STR_PAD_LEFT);
    }

    /** One field: ID, two-digit length, value (pixCode.R3). */
    private static function tlv(string $id, string $value): string
    {
        return $id . \str_pad((string) \strlen($value), 2, '0', STR_PAD_LEFT) . $value;
    }
}
