<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\Internal\Respond;
use PHPUnit\Framework\TestCase;

/** The eval line handler: a request that is not an object, an option of the wrong type, and an error with a Retry-After. */
final class RespondTest extends TestCase
{
    public function testARequestThatIsNotAnObjectIsMalformed(): void
    {
        $malformed = ['crash' => 'LogicException: malformed request'];
        self::assertSame($malformed, Respond::line('5'));
        self::assertSame($malformed, Respond::line('null'));
        self::assertSame($malformed, Respond::line('{"fn":"ibge.listStates","args":"x"}'));
    }

    public function testOptionsThatAreNotAnObjectAreInvalidArgumentNamingOptions(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'ibge.listStates',
                'message' => 'ibge.listStates: options must be an object',
                'rule' => 'C-OPT-1',
                'field' => 'options',
            ]],
            Respond::line('{"fn":"ibge.listStates","options":"x"}'),
        );
    }

    public function testAnOptionOfTheWrongTypeIsInvalidArgument(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'ibge.listStates',
                'message' => 'ibge.listStates: baseUrl must be a string',
                'rule' => 'C-OPT-2',
                'field' => 'baseUrl',
            ]],
            Respond::line('{"fn":"ibge.listStates","options":{"baseUrl":5}}'),
        );
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'ibge.listStates',
                'message' => 'ibge.listStates: timeout must be a number of seconds',
                'rule' => 'C-OPT-2',
                'field' => 'timeout',
            ]],
            Respond::line('{"fn":"ibge.listStates","options":{"timeout":"x"}}'),
        );
    }

    public function testRateLimitedCarriesItsRetryAfter(): void
    {
        $seconds = \BrasilInterface\Apis\Internal\Http::$transport;
        \BrasilInterface\Apis\Internal\Http::$transport = static fn(): \BrasilInterface\Apis\Internal\Reply => new \BrasilInterface\Apis\Internal\Reply(429, '', '7');
        try {
            self::assertSame(
                ['error' => [
                    'kind' => 'rate_limited',
                    'function' => 'ibge.listStates',
                    'message' => 'ibge.listStates: HTTP 429',
                    'rule' => 'C-ERR-2',
                    'field' => null,
                    'retryAfter' => 7,
                ]],
                Respond::line('{"fn":"ibge.listStates","options":{"baseUrl":"https://api.example"}}'),
            );
        } finally {
            \BrasilInterface\Apis\Internal\Http::$transport = $seconds;
        }
    }

    public function testAnUndeclaredOptionIsInvalidArgumentNamingTheKey(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'ibge.listStates',
                'message' => 'ibge.listStates: unknown option mode',
                'rule' => 'C-OPT-1',
                'field' => 'mode',
            ]],
            Respond::line('{"fn":"ibge.listStates","options":{"mode":"strict"}}'),
        );
    }

    public function testAListOfOptionsIsInvalidArgumentNamingOptions(): void
    {
        self::assertSame(
            ['error' => [
                'kind' => 'invalid_argument',
                'function' => 'ibge.listStates',
                'message' => 'ibge.listStates: options must be an object',
                'rule' => 'C-OPT-1',
                'field' => 'options',
            ]],
            Respond::line('{"fn":"ibge.listStates","options":[]}'),
        );
    }

    public function testAnUnknownFunctionWithOptionsIsACrash(): void
    {
        self::assertSame(
            ['crash' => 'LogicException: unknown function: nope.fn'],
            Respond::line('{"fn":"nope.fn","options":{"x":1}}'),
        );
    }

    public function testARequestPhpCannotSendIsRefused(): void
    {
        $refused = [
            'not representable: startDate is not a string in PHP' => '{"fn":"bcbSgs.getSeries","args":[433,5,"2024-01-02"]}',
            'ibge.listStates takes 0 arguments, got 1' => '{"fn":"ibge.listStates","args":["x"]}',
        ];
        foreach ($refused as $message => $line) {
            self::assertSame(['refused' => $message], Respond::line($line));
        }
    }

    public function testANumberBelowTheIntRangeIsHeldAtTheEndAndNeverWraps(): void
    {
        // -2^64 + 2048 is whole and past the int range: held at PHP_INT_MIN (DEC-336), not cast to a wrapped code 2048.
        $seconds = \BrasilInterface\Apis\Internal\Http::$transport;
        \BrasilInterface\Apis\Internal\Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        try {
            $error = Respond::line('{"fn":"bcbSgs.getSeries","args":[-18446744073709549568,"2024-01-02","2024-01-03"]}')['error'] ?? null;
            self::assertIsArray($error);
            self::assertSame('bcbSgs.R1', $error['rule']);
        } finally {
            \BrasilInterface\Apis\Internal\Http::$transport = $seconds;
        }
    }

    public function testANumberThatIsNotWholeOrIsPastTheIntRangeIsRefusedByItsRule(): void
    {
        foreach (['1.5', '0.0', '1e20', '-1e20', '"433"'] as $code) {
            $error = Respond::line('{"fn":"bcbSgs.getSeries","args":[' . $code . ',5,"2024-01-02"]}')['error'] ?? null;
            self::assertIsArray($error, $code);
            self::assertSame('bcbSgs.R1', $error['rule']);
        }
    }
}
