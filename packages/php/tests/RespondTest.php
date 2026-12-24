<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Respond;
use PHPUnit\Framework\TestCase;

final class RespondTest extends TestCase
{
    public function testDefaultsMissingArgsAndOptions(): void
    {
        self::assertSame(['returns' => true], Respond::line('{"fn":"cpf.isValid","args":["17286809725"]}'));
        $generated = Respond::line('{"fn":"cpf.generate"}');
        self::assertArrayHasKey('returns', $generated);
        self::assertIsString($generated['returns']);
    }

    public function testReportsAnUnknownFunctionAndAnyOtherFailureAsACrash(): void
    {
        self::assertSame(['crash' => 'LogicException: unknown function: nope.fn'], Respond::line('{"fn":"nope.fn"}'));
        $notJson = Respond::line('not json');
        self::assertArrayHasKey('crash', $notJson);
        self::assertIsString($notJson['crash']);
        self::assertStringStartsWith('JsonException:', $notJson['crash']);
    }

    public function testAWholeNumberWrittenAsAFloatIsAnInteger(): void
    {
        $add = static fn(string $n): array => Respond::line('{"fn":"date.addBusinessDays","args":["2026-12-21",' . $n . ']}');
        self::assertSame(['returns' => '2026-12-23'], $add('2.0'));
        // 2^63 is held at PHP_INT_MAX and -1.4e19 at PHP_INT_MIN; a cast would wrap them to a negative and a positive n.
        foreach (['1e20' => 'out_of_range', '-1e20' => 'invalid_argument', '1.5' => 'invalid_argument', '9223372036854775808' => 'out_of_range', '-14000000000000000000' => 'invalid_argument'] as $n => $kind) {
            $error = $add($n)['error'] ?? null;
            self::assertIsArray($error);
            self::assertSame($kind, $error['kind']);
        }
    }

    public function testAMissingArgumentIsRefusedNotReadPastTheEnd(): void
    {
        // The second argument is missing: it is not text, so the request is refused, not retried until the stack runs out.
        self::assertArrayHasKey('refused', Respond::line('{"fn":"date.differenceInBusinessDays","args":[1]}'));
    }

    public function testTheRequestDepthLimitIs512(): void
    {
        // 509 arrays inside the options object decode; one more is past the limit of json_decode.
        $deep = static fn(int $arrays): string => '{"fn":"date.isBusinessDay","args":["2026-12-21"],"options":{"x":' . str_repeat('[', $arrays) . str_repeat(']', $arrays) . '}}';
        $reply = Respond::line($deep(509));
        self::assertIsArray($reply['error'] ?? null);
        self::assertSame('C-OPT-1', $reply['error']['rule'] ?? null);
        self::assertArrayHasKey('crash', Respond::line($deep(510)));
    }

    public function testRejectsAMalformedRequest(): void
    {
        $malformed = ['crash' => 'LogicException: malformed request'];
        self::assertSame($malformed, Respond::line('"cpf.isValid"'));
        self::assertSame($malformed, Respond::line('[]'));
        self::assertSame($malformed, Respond::line('{"fn":"cpf.isValid","args":"17286809725"}'));
    }

    public function testOptionsThatAreNotAnObjectAreInvalidArgumentNamingOptions(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'cpf.isValid',
                'message' => 'cpf.isValid: options must be an object',
                'rule' => 'C-OPT-1',
                'field' => 'options',
            ]],
            Respond::line('{"fn":"cpf.isValid","options":"strict"}'),
        );
    }

    public function testAnOptionOfTheWrongTypeIsInvalidArgument(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'cpf.format',
                'message' => 'cpf.format: obfuscate must be true or false',
                'rule' => 'C-OPT-2',
                'field' => 'obfuscate',
            ]],
            Respond::line('{"fn":"cpf.format","args":["17286809725"],"options":{"obfuscate":"yes"}}'),
        );
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'voterId.isValid',
                'message' => 'voterId.isValid: mode must be a string',
                'rule' => 'C-OPT-2',
                'field' => 'mode',
            ]],
            Respond::line('{"fn":"voterId.isValid","args":["102345670388"],"options":{"mode":true}}'),
        );
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'date.isHoliday',
                'message' => 'date.isHoliday: uf must be a string',
                'rule' => 'C-NORM-9',
                'field' => 'uf',
            ]],
            Respond::line('{"fn":"date.isHoliday","args":["2026-01-01"],"options":{"uf":5}}'),
        );
    }

    public function testBrasilInterfaceErrorsCarryTheFiveFields(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_check_digit',
                'function' => 'cpf.getInfo',
                'message' => 'cpf.getInfo: check digits do not match',
                'rule' => 'cpf.R4',
                'field' => null,
            ]],
            Respond::line('{"fn":"cpf.getInfo","args":["17286809726"]}'),
        );
    }

    public function testNonObjectRequestsAndNonStringFunctionsAreMalformed(): void
    {
        $malformed = ['crash' => 'LogicException: malformed request'];
        self::assertSame($malformed, Respond::line('5'));
        self::assertSame($malformed, Respond::line('null'));
        self::assertSame($malformed, Respond::line('{"fn":5}'));
    }

    public function testAPixArgumentThatIsNotAnObjectIsInvalidArgumentNamingFields(): void
    {
        foreach (['null', '42', '"x"', '[]', '[{}]'] as $record) {
            self::assertSame(
                ['error' => [
                    'kind' => 'invalid_argument',
                    'function' => 'pixCode.build',
                    'message' => 'pixCode.build: fields must be an object',
                    'rule' => 'pixCode.R34',
                    'field' => 'fields',
                ]],
                Respond::line('{"fn":"pixCode.build","args":[' . $record . ']}'),
            );
        }
    }

    public function testAnEnumOptionReachesTheLibraryAsItsCase(): void
    {
        self::assertSame(
            ['returns' => 'catorze reais'],
            Respond::line('{"fn":"currency.convertToWords","args":["14"],"options":{"fourteen":"catorze"}}'),
        );
    }

    public function testAPixFieldOfTheWrongTypeIsInvalidArgument(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'pixCode.build',
                'message' => 'pixCode.build: bad pixKey',
                'rule' => 'pixCode.R34',
                'field' => 'pixKey',
            ]],
            Respond::line('{"fn":"pixCode.build","args":[{"pixKey":5,"merchantName":"A","merchantCity":"B"}]}'),
        );
    }

    public function testAnUndeclaredOptionIsInvalidArgumentNamingTheKey(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'cpf.parse',
                'message' => 'cpf.parse: unknown option mode',
                'rule' => 'C-OPT-1',
                'field' => 'mode',
            ]],
            Respond::line('{"fn":"cpf.parse","args":["17286809725"],"options":{"mode":"strict"}}'),
        );
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'cpf.format',
                'message' => 'cpf.format: unknown option nope',
                'rule' => 'C-OPT-1',
                'field' => 'nope',
            ]],
            Respond::line('{"fn":"cpf.format","args":["17286809725"],"options":{"obfuscate":true,"nope":1}}'),
        );
    }

    public function testAnOptionsValueThatIsNotAnObjectIsInvalidArgumentNamingOptions(): void
    {
        foreach (['[]', '[1]', '"x"', '5'] as $options) {
            self::assertSame(
                ['error' => [
                    'kind' => 'invalid_argument',
                    'function' => 'cpf.format',
                    'message' => 'cpf.format: options must be an object',
                    'rule' => 'C-OPT-1',
                    'field' => 'options',
                ]],
                Respond::line('{"fn":"cpf.format","args":["17286809725"],"options":' . $options . '}'),
            );
        }
    }

    public function testAMissingOptionsIsTheSameAsAnEmptyObject(): void
    {
        self::assertSame(
            Respond::line('{"fn":"cpf.format","args":["17286809725"]}'),
            Respond::line('{"fn":"cpf.format","args":["17286809725"],"options":{}}'),
        );
    }

    public function testAnUndeclaredRecordFieldIsInvalidArgumentNamingTheField(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'pixCode.build',
                'message' => 'pixCode.build: unknown field ammount',
                'rule' => 'C-OPT-1',
                'field' => 'ammount',
            ]],
            Respond::line('{"fn":"pixCode.build","args":[{"pixKey":"k","merchantName":"A","merchantCity":"B","ammount":"1"}]}'),
        );
    }

    /** A numeric field name is an integer key in PHP, and it still goes to the error as the string it was. */
    public function testANumericUnknownRecordFieldIsNamedAsAString(): void
    {
        $line = Respond::line('{"fn":"pixCode.build","args":[{"pixKey":"k","merchantName":"A","merchantCity":"B","7":"1"}]}');
        self::assertIsArray($line['error'] ?? null);
        self::assertSame('invalid_argument', $line['error']['kind'] ?? null);
        self::assertSame('7', $line['error']['field'] ?? null);
    }

    public function testAnUnknownFunctionWithOptionsIsACrash(): void
    {
        self::assertSame(
            ['crash' => 'LogicException: unknown function: nope.fn'],
            Respond::line('{"fn":"nope.fn","options":{"x":1}}'),
        );
    }

    public function testAnEmptyRecordFailsOnItsFirstField(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'pixCode.build',
                'message' => 'pixCode.build: bad pixKey',
                'rule' => 'pixCode.R34',
                'field' => 'pixKey',
            ]],
            Respond::line('{"fn":"pixCode.build","args":[{}]}'),
        );
    }

    public function testARequestPhpCannotSendIsRefused(): void
    {
        $refused = [
            'not representable: value is not a string in PHP' => '{"fn":"cpf.isValid","args":[17286809725]}',
            'not representable: endDate is not a string in PHP' => '{"fn":"date.differenceInBusinessDays","args":[1,null]}',
            'cpf.isValid takes 1 arguments, got 2' => '{"fn":"cpf.isValid","args":["17286809725","x"]}',
        ];
        foreach ($refused as $message => $line) {
            self::assertSame(['refused' => $message], Respond::line($line));
        }
    }

    public function testAnOptionOrAnotherArgumentIsJudgedBeforeAnArgumentThatIsNotText(): void
    {
        $lines = [
            '{"fn":"date.isBusinessDay","args":[5],"options":{"uf":"XX"}}' => 'C-NORM-9',
            '{"fn":"date.isBusinessDay","args":[5],"options":{"uf":5}}' => 'C-NORM-9',
            '{"fn":"date.addBusinessDays","args":[5,1.5]}' => 'date.R18',
        ];
        foreach ($lines as $line => $rule) {
            $error = Respond::line($line)['error'] ?? null;
            self::assertIsArray($error);
            self::assertSame($rule, $error['rule']);
        }
    }
}
