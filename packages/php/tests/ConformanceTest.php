<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Respond;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\Attributes\Group;
use PHPUnit\Framework\TestCase;

/**
 * Every spec case through Respond::line, the handler the eval program uses, compared the way
 * tools/conformance/run.py compares. Property cases and the not-applicable tags of conformance.json
 * stay with the shared runner.
 */
final class ConformanceTest extends TestCase
{
    /** Two cases that walk years of days: about two minutes each under coverage, so testSlowCase runs them without a driver. */
    private const SLOW = ['date.addBusinessDays.0018', 'date.differenceInBusinessDays.0010'];

    /** @return iterable<string, array{array<mixed>}> */
    public static function cases(): iterable
    {
        return self::specCases(false);
    }

    /** @return iterable<string, array{array<mixed>}> */
    public static function slowCases(): iterable
    {
        return self::specCases(true);
    }

    /** @return iterable<string, array{array<mixed>}> the spec cases in SLOW when $slow, else the others */
    private static function specCases(bool $slow): iterable
    {
        $naTags = self::strings(self::decodeFile(dirname(__DIR__) . '/conformance.json')['na_tags'] ?? []);
        foreach (self::files() as $file) {
            $doc = self::decodeFile($file);
            if (($doc['package'] ?? 'core') !== 'core') {
                continue;
            }
            foreach (self::asArray($doc['cases'] ?? []) as $case) {
                $case = self::asArray($case);
                $expect = self::asArray($case['expect'] ?? []);
                $tags = self::strings($case['tags'] ?? []);
                if (array_key_exists('property', $expect) || array_intersect($tags, $naTags) !== []) {
                    continue;
                }
                if (in_array(self::str($case['id'] ?? ''), self::SLOW, true) !== $slow) {
                    continue;
                }
                yield basename($file) . ' ' . self::str($case['id'] ?? '') => [$case];
            }
        }
    }

    public function testTheSpecCasesAreFound(): void
    {
        self::assertNotEmpty(iterator_to_array(self::cases()));
    }

    /** @param array<mixed> $case */
    #[DataProvider('cases')]
    public function testCase(array $case): void
    {
        $line = json_encode(
            // Options are an object on the wire, so an empty set is {} and not the list [] (C-OPT-1).
            ['fn' => $case['fn'], 'args' => $case['args'], 'options' => (object) ($case['options'] ?? [])],
            JSON_THROW_ON_ERROR,
        );
        $got = self::wire(Respond::line($line));
        $expect = self::asArray($case['expect'] ?? []);

        if (array_key_exists('error', $expect)) {
            $kind = self::asArray($expect['error'])['kind'] ?? null;
            $seen = self::asArray($got['error'] ?? null);
            self::assertSame([$kind, $case['fn']], [$seen['kind'] ?? null, $seen['function'] ?? null]);
            self::assertTrue(is_string($seen['message'] ?? null) && $seen['message'] !== '');
            self::assertArrayHasKey('rule', $seen);
            self::assertIsString($seen['rule']);
            self::assertSame($kind === 'invalid_argument', is_string($seen['field'] ?? null));
        } elseif (array_key_exists('matches', $expect)) {
            self::assertArrayHasKey('returns', $got);
            self::assertIsString($got['returns']);
            self::assertMatchesRegularExpression('~\A(?:' . self::str($expect['matches']) . ')\z~u', $got['returns']);
        } else {
            self::assertSame(self::canon(['returns' => $expect['returns'] ?? null]), self::canon($got));
        }
    }

    /**
     * Skip-coverage: the slow cases run here, without the driver. DateEdgeTest keeps a small case of each rule they cover.
     *
     * @param array<mixed> $case
     */
    #[Group('skip-coverage')]
    #[DataProvider('slowCases')]
    public function testSlowCase(array $case): void
    {
        $this->testCase($case);
    }

    /** @return list<string> the spec case files: spec/cases in the repository root */
    private static function files(): array
    {
        $found = glob(dirname(__DIR__, 3) . '/spec/cases/*.json');

        return $found === false ? [] : $found;
    }

    /** @return array<string> */
    private static function strings(mixed $value): array
    {
        return array_map(self::str(...), self::asArray($value));
    }

    /** @return array<mixed> */
    private static function decodeFile(string $file): array
    {
        return self::asArray(json_decode((string) file_get_contents($file), true, 512, JSON_THROW_ON_ERROR));
    }

    /** @return array<mixed> */
    private static function asArray(mixed $value): array
    {
        return is_array($value) ? $value : [];
    }

    private static function str(mixed $value): string
    {
        return is_string($value) ? $value : '';
    }

    /**
     * The response as the eval program writes it: a decoded JSON value, objects as arrays.
     *
     * @param array<string, mixed> $response
     * @return array<mixed>
     */
    private static function wire(array $response): array
    {
        return self::asArray(json_decode(json_encode($response, JSON_THROW_ON_ERROR), true, 512, JSON_THROW_ON_ERROR));
    }

    /** Key order is not part of a value; a string and a number stay different. */
    private static function canon(mixed $value): string
    {
        return json_encode(self::sorted($value), JSON_THROW_ON_ERROR);
    }

    private static function sorted(mixed $value): mixed
    {
        if (!is_array($value)) {
            return $value;
        }
        $value = array_map(self::sorted(...), $value);
        if (!array_is_list($value)) {
            ksort($value);
        }

        return $value;
    }
}
