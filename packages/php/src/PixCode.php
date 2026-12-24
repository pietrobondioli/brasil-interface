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
    private const MAX_ADDITIONAL = 29; // R18
    private const CRC_LENGTH = 4;
    private const PRINTABLE = '/\A[ -~]*\z/'; // R2
    private const FIELD = '/\A[0-9]{4}\z/';
    private const CRC = '/\A[0-9A-Fa-f]{4}\z/';
    private const AMOUNT = '/\A(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?\z/'; // R21
    private const AMOUNT_CHARS = '/\A[+-]?[0-9]+(?:\.[0-9]+)?\z/'; // R22: a number written out of the form
    private const AMOUNT_MAX = 13;
    private const REQUIRED = ['00', '52', '53', '58', '59', '60', '62', '63']; // R7

    /** What each root field must match when it is there: ID, pattern, rule (R23 to R27). */
    private const ROOT = [
        ['52', '/\A[0-9]{4}\z/', 'pixCode.R23'],
        ['53', '/\A986\z/', 'pixCode.R23'],
        ['58', '/\ABR\z/', 'pixCode.R23'],
        ['59', '/\A.{1,25}\z/', 'pixCode.R24'],
        ['60', '/\A.{1,15}\z/', 'pixCode.R25'],
        ['61', '/\A.+\z/', 'pixCode.R26'],
        ['01', '/\A.{2}\z/', 'pixCode.R27'],
    ];

    /** What each field of the Pix template must match when it is there (R14, R15, R17). */
    private const PIX = [
        ['01', '/\A.{1,77}\z/', 'pixCode.R14'],
        ['02', '/\A.{1,72}\z/', 'pixCode.R15'],
        ['25', '/\A(?![A-Za-z][A-Za-z0-9+.\-]*:\/\/).{1,77}\z/', 'pixCode.R17'],
    ];

    /** What each text field of build() must match, and the rule it breaks (R15, R20, R24, R25, R33). */
    private const INPUT = [
        'pixKey' => ['/\A[!-~]{1,77}\z/', 'pixCode.R33'],
        'merchantName' => ['/\A[ -~]{1,25}\z/', 'pixCode.R24'],
        'merchantCity' => ['/\A[ -~]{1,15}\z/', 'pixCode.R25'],
        'txid' => ['/\A(?:\*{3}|[A-Za-z0-9]{1,25})\z/', 'pixCode.R20'],
        'description' => ['/\A[ -~]{1,72}\z/', 'pixCode.R15'],
    ];

    /**
     * Whether the payload is a Pix code whose CRC matches (pixCode.R1 to R35, R9).
     */
    public static function isValid(string $value): bool
    {
        return self::read($value) instanceof PixCodeInfo && self::crcOk($value);
    }

    /**
     * The fields of a Pix code whose shape and CRC are right (pixCode.R1 to R35, R9).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not a Pix code
     * @throws BrasilInterfaceException invalid_check_digit when the CRC does not match
     */
    public static function getInfo(string $value): PixCodeInfo
    {
        $fn = 'pixCode.getInfo';
        $reading = self::read($value);
        if (!$reading instanceof PixCodeInfo) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is not a Pix code", rule: $reading);
        }
        if (!self::crcOk($value)) {
            throw new BrasilInterfaceException(ErrorKind::InvalidCheckDigit, $fn, "{$fn}: the CRC does not match", rule: 'pixCode.R9');
        }

        return $reading;
    }

    /**
     * A static code (pixCode.R31, R32). Nothing is trimmed, cut or changed (R34).
     *
     * @throws BrasilInterfaceException invalid_argument when a field is bad or the code is too long
     */
    public static function build(PixCodeInput $fields): string
    {
        self::checkFields($fields);
        // checkFields refused a null required field, so these are text.
        $pixKey = (string) $fields->pixKey;
        $merchantName = (string) $fields->merchantName;
        $merchantCity = (string) $fields->merchantCity;
        $pix = self::tlv('00', self::GUI) . self::tlv('01', $pixKey)
            . ($fields->description === null ? '' : self::tlv('02', $fields->description));
        if (\strlen($pix) > self::MAX_TEMPLATE) {
            throw BrasilInterfaceException::badArgument('pixCode.build', 'description', 'pixCode.R16', 'bad description');
        }
        $body = \implode('', [
            self::tlv('00', '01'),
            self::tlv('26', $pix),
            self::tlv('52', '0000'),
            self::tlv('53', '986'),
            $fields->amount === null ? '' : self::tlv('54', $fields->amount),
            self::tlv('58', 'BR'),
            self::tlv('59', $merchantName),
            self::tlv('60', $merchantCity),
            self::tlv('62', self::tlv('05', $fields->txid ?? self::NO_TXID)),
            '6304',
        ]);

        return $body . self::crc16($body);
    }

    /** The fields of a Pix code, or the first rule of its shape that fails (R1 to R35). */
    private static function read(string $value): PixCodeInfo|string
    {
        $text = \preg_match('//u', $value) === 1 ? Normalise::trim($value) : null;
        if ($text === null || \mb_strlen($text, 'UTF-8') > self::MAX_CHARS) {
            return 'pixCode.R1';
        }
        $layout = \preg_match(self::PRINTABLE, $text) === 1 ? self::layoutOf($text) : 'pixCode.R2';
        if (\is_string($layout)) {
            return $layout;
        }
        [$fields, $nested] = $layout;
        $root = self::toMap($fields);
        $sub = self::toMap($nested['62'] ?? []);
        $templates = [];
        foreach ($nested as $id => $template) {
            if ((string) $id !== '62') {
                $templates[] = self::toMap($template);
            }
        }
        $pix = \array_values(\array_filter($templates, static fn(array $t): bool => \strtolower($t['00'] ?? '') === self::GUI));
        $repeated = \array_filter($nested, static fn(array $t): bool => \count(self::toMap($t)) !== \count($t));
        $rule = self::rootRule($fields, $root, $sub)
            ?? self::pixRule($templates, $pix)
            ?? self::rootValuesRule($root, $sub['05'])
            ?? ($repeated === [] ? null : 'pixCode.R35');
        if ($rule !== null) {
            return $rule;
        }

        return new PixCodeInfo(
            pixKey: $pix[0]['01'] ?? null,
            url: $pix[0]['25'] ?? null,
            description: $pix[0]['02'] ?? null,
            amount: $root['54'] ?? null,
            txid: $sub['05'],
            merchantName: $root['59'],
            merchantCity: $root['60'],
        );
    }

    /** Whether the last four characters are the CRC of the rest (R9). */
    private static function crcOk(string $value): bool
    {
        $text = Normalise::trim($value);

        return self::crc16(\substr($text, 0, -self::CRC_LENGTH)) === \substr($text, -self::CRC_LENGTH);
    }

    /**
     * The root fields and the templates by ID (the templates of fields 26 to 51 and 62), or the rule of a bad layout (R3, R4).
     *
     * @return array{list<array{string, string}>, array<int|string, list<array{string, string}>>}|string
     */
    private static function layoutOf(string $text): array|string
    {
        $fields = self::fieldsOf($text);
        if ($fields === null) {
            return 'pixCode.R3';
        }
        $nested = [];
        foreach ($fields as [$id, $value]) {
            if ((\strcmp($id, '26') >= 0 && \strcmp($id, '51') <= 0) || $id === '62') {
                $template = self::fieldsOf($value);
                if ($template === null) {
                    return 'pixCode.R4';
                }
                $nested[$id] = $template;
            }
        }

        return [$fields, $nested];
    }

    /**
     * The fields of a payload or template in order, repeated IDs kept; null on a bad layout (R3).
     *
     * @return list<array{string, string}>|null
     */
    private static function fieldsOf(string $text): ?array
    {
        $fields = [];
        $at = 0;
        while ($at < \strlen($text)) {
            $head = \substr($text, $at, 4);
            if (\preg_match(self::FIELD, $head) !== 1) {
                return null;
            }
            $end = $at + 4 + (int) \substr($head, 2);
            if ($end > \strlen($text)) {
                return null;
            }
            $fields[] = [\substr($head, 0, 2), \substr($text, $at + 4, $end - $at - 4)];
            $at = $end;
        }

        return $fields;
    }

    /**
     * The fields as an ID to value map, the last of a repeated ID winning.
     *
     * @param list<array{string, string}> $fields
     * @return array<int|string, string>
     */
    private static function toMap(array $fields): array
    {
        return \array_column($fields, 1, 0);
    }

    /**
     * The first rule the root fields break (R5 to R10), or null. The repeated IDs of the root are R5.
     *
     * @param list<array{string, string}> $fields
     * @param array<int|string, string> $root
     * @param array<int|string, string> $sub
     */
    private static function rootRule(array $fields, array $root, array $sub): ?string
    {
        if (\count($root) !== \count($fields)) {
            return 'pixCode.R5';
        }
        if (($root['00'] ?? '01') !== '01') {
            return 'pixCode.R6';
        }
        foreach (self::REQUIRED as $id) {
            if (!\array_key_exists($id, $root)) {
                return 'pixCode.R7';
            }
        }
        if (!\array_key_exists('05', $sub)) {
            return 'pixCode.R7';
        }
        if ($fields[\array_key_last($fields)][0] !== '63') {
            return 'pixCode.R8';
        }
        if (\preg_match(self::CRC, $root['63']) !== 1) {
            return 'pixCode.R9';
        }

        return $root['63'] === \strtoupper($root['63']) ? null : 'pixCode.R10';
    }

    /**
     * The rule the Pix templates break (R11 to R17), or null: one GUI template, with a key or a URL, whose fields match.
     *
     * @param list<array<int|string, string>> $templates
     * @param list<array<int|string, string>> $pix the templates with the GUI
     */
    private static function pixRule(array $templates, array $pix): ?string
    {
        foreach ($templates as $template) {
            if (!\array_key_exists('00', $template)) {
                return 'pixCode.R11';
            }
        }
        if ($pix === []) {
            return 'pixCode.R11';
        }
        if (\count($pix) > 1) {
            return 'pixCode.R12';
        }
        if (!\array_key_exists('01', $pix[0]) && !\array_key_exists('25', $pix[0])) {
            return 'pixCode.R13';
        }

        return self::firstMismatch($pix[0], self::PIX);
    }

    /**
     * The rule the values of the root fields break (R18, R21 to R27), or null.
     *
     * @param array<int|string, string> $root
     */
    private static function rootValuesRule(array $root, string $txid): ?string
    {
        if ($txid === '' || \strlen($root['62']) > self::MAX_ADDITIONAL) {
            return 'pixCode.R18';
        }
        $rule = \array_key_exists('54', $root) ? self::amountRule($root['54']) : null;

        return $rule ?? self::firstMismatch($root, self::ROOT);
    }

    /**
     * The rule of the first field that is there and does not match, or null.
     *
     * @param array<int|string, string> $fields
     * @param list<array{string, string, string}> $rules ID, pattern, rule
     */
    private static function firstMismatch(array $fields, array $rules): ?string
    {
        foreach ($rules as [$id, $pattern, $rule]) {
            if (\array_key_exists($id, $fields) && \preg_match($pattern, $fields[$id]) !== 1) {
                return $rule;
            }
        }

        return null;
    }

    /** The rule an amount breaks: R21 for the form, R22 for a number written out of it, or null. */
    private static function amountRule(string $amount): ?string
    {
        if (\preg_match(self::AMOUNT, $amount) === 1) {
            return null;
        }
        $written = \strlen($amount) <= self::AMOUNT_MAX && \preg_match(self::AMOUNT_CHARS, $amount) === 1;

        return $written ? 'pixCode.R22' : 'pixCode.R21';
    }

    /** Every field of build() keeps its rule, in the order of the fields. A null required field is R34; a null optional field is absent (R2, R15, R20 to R25, R33, R34). */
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
        foreach ($values as $name => $value) {
            if ($value === null) {
                if (\in_array($name, ['pixKey', 'merchantName', 'merchantCity'], true)) {
                    throw BrasilInterfaceException::badArgument('pixCode.build', $name, 'pixCode.R34', "bad {$name}");
                }
                continue;
            }
            $rule = self::fieldRule($name, $value);
            if ($rule !== null) {
                throw BrasilInterfaceException::badArgument('pixCode.build', $name, $rule, "bad {$name}");
            }
        }
    }

    /** The rule a field of build() breaks, or null: printable text (R2), the amount form (R21, R22), then the field's own rule. */
    private static function fieldRule(string $name, string $value): ?string
    {
        if ($name === 'amount') {
            return self::amountRule($value);
        }
        if (\in_array($name, ['merchantName', 'merchantCity', 'description'], true) && \preg_match(self::PRINTABLE, $value) !== 1) {
            return 'pixCode.R2';
        }
        [$pattern, $rule] = self::INPUT[$name];

        return \preg_match($pattern, $value) === 1 ? null : $rule;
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
