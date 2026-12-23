<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\Internal\Respond;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/**
 * Every apis case of spec/cases and tools/replay/cases through Respond::line, the handler the eval program uses,
 * compared the way tools/conformance/run.py compares. A case with a fixture runs against tools/replay/server.py,
 * as the runner does; property cases and the not-applicable tags of conformance.json stay with the shared runner.
 */
final class ConformanceTest extends TestCase
{
    private const NO_REQUEST = 'sem-requisicao';
    private const RETRY_AFTER_SLACK = 2;

    /** @var resource|null */
    private static $server = null;
    /** @var array<int, resource> */
    private static array $pipes = [];
    private static string $root = '';

    /** @return iterable<string, array{array<mixed>}> */
    public static function cases(): iterable
    {
        $naTags = self::strings(self::decodeFile(dirname(__DIR__) . '/conformance.json')['na_tags'] ?? []);
        foreach (self::files() as $file) {
            $doc = self::decodeFile($file);
            if (($doc['package'] ?? 'core') !== 'apis') {
                continue;
            }
            foreach (self::asArray($doc['cases'] ?? []) as $case) {
                $case = self::asArray($case);
                $expect = self::asArray($case['expect'] ?? []);
                $tags = self::strings($case['tags'] ?? []);
                if (array_key_exists('property', $expect) || array_intersect($tags, $naTags) !== []) {
                    continue;
                }
                yield basename($file) . ' ' . self::str($case['id'] ?? '') => [$case];
            }
        }
    }

    public static function tearDownAfterClass(): void
    {
        if (self::$server !== null) {
            fclose(self::$pipes[0]);
            fclose(self::$pipes[1]);
            proc_close(self::$server);
            self::$server = null;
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
        $fn = self::str($case['fn'] ?? '');
        $options = self::asArray($case['options'] ?? []);
        $key = null;
        if (array_key_exists('fixture', $case)) {
            // Same key as tools/conformance/run.py: case id, domain, fixture.
            $fixture = self::str($case['fixture']);
            $key = self::str($case['id']) . '/' . explode('.', $fn)[0] . '/' . $fixture;
            $slash = str_ends_with(self::str($options['baseUrl'] ?? ''), '/') ? '/' : '';
            $url = ['baseUrl' => self::replayRoot() . '/' . $key . $slash];
            $options = $fixture === self::NO_REQUEST ? array_merge($url, $options) : array_merge($options, $url);
        }

        // Options are an object on the wire, so an empty set is {} and not the list [] (C-OPT-1).
        $line = json_encode(['fn' => $fn, 'args' => $case['args'] ?? [], 'options' => (object) $options], JSON_THROW_ON_ERROR);
        $got = self::wire(Respond::line($line));
        $expect = self::asArray($case['expect'] ?? []);

        if (array_key_exists('error', $expect)) {
            $want = self::asArray($expect['error']);
            self::assertSame(['error'], array_keys($got));
            $seen = self::asArray($got['error']);
            self::assertSame([$want['kind'] ?? null, $fn], [$seen['kind'] ?? null, $seen['function'] ?? null]);
            self::assertTrue(is_string($seen['message'] ?? null) && $seen['message'] !== '');
            self::assertArrayHasKey('rule', $seen);
            self::assertIsString($seen['rule']);
            // C-ERR-3: an invalid_argument names its field; an invalid_input may name the field it refuses (brasilApi.R2).
            if (($want['kind'] ?? null) === 'invalid_argument') {
                self::assertIsString($seen['field'] ?? null);
            }
            self::assertRetryAfter($want, $seen);
        } elseif (array_key_exists('matches', $expect)) {
            self::assertArrayHasKey('returns', $got);
            self::assertIsString($got['returns']);
            self::assertMatchesRegularExpression('~\A(?:' . self::str($expect['matches']) . ')\z~u', $got['returns']);
        } else {
            self::assertSame(self::canon(['returns' => $expect['returns'] ?? null]), self::canon($got));
        }

        if ($key !== null) {
            self::assertSame('', self::fetch('/_check/' . $key), 'the replay of ' . $key . ' did not match');
        }
    }

    /**
     * A Retry-After is compared only when the case names one: seconds within the runner's slack, else exactly.
     *
     * @param array<mixed> $want
     * @param array<mixed> $seen
     */
    private static function assertRetryAfter(array $want, array $seen): void
    {
        if (!array_key_exists('retryAfter', $want)) {
            return;
        }
        $after = $want['retryAfter'];
        $got = $seen['retryAfter'] ?? null;
        if (is_int($after) && is_int($got)) {
            self::assertLessThanOrEqual(self::RETRY_AFTER_SLACK, abs($after - $got));

            return;
        }
        self::assertSame($after, $got);
    }

    /** The replay server, started on first use: `python3 -I tools/replay/server.py` prints `LISTENING <port>`. */
    private static function replayRoot(): string
    {
        if (self::$root === '') {
            $dir = dirname(__DIR__, 4);
            $server = proc_open(
                ['python3', '-I', $dir . '/tools/replay/server.py'],
                [0 => ['pipe', 'r'], 1 => ['pipe', 'w'], 2 => ['file', '/dev/null', 'w']],
                self::$pipes,
                $dir,
            );
            if (!is_resource($server)) {
                self::fail('the replay server did not start');
            }
            self::$server = $server;
            $line = (string) fgets(self::$pipes[1]);
            self::$root = 'http://127.0.0.1:' . trim(substr($line, strlen('LISTENING ')));
        }

        return self::$root;
    }

    /** The body of a GET to the replay server. */
    private static function fetch(string $path): string
    {
        $curl = curl_init(self::replayRoot() . $path);
        curl_setopt_array($curl, [CURLOPT_RETURNTRANSFER => true]);
        $body = curl_exec($curl);

        return is_string($body) ? $body : self::fail("no answer for {$path}");
    }

    /** @return list<string> the case files: spec/cases and tools/replay/cases, in the repository root */
    private static function files(): array
    {
        $root = dirname(__DIR__, 4);
        $spec = glob($root . '/spec/cases/*.json');
        $replay = glob($root . '/tools/replay/cases/*.json');

        return array_merge($spec === false ? [] : $spec, $replay === false ? [] : $replay);
    }

    /** @return array<mixed> */
    private static function decodeFile(string $file): array
    {
        return self::asArray(json_decode((string) file_get_contents($file), true, 512, JSON_THROW_ON_ERROR));
    }

    /** @return array<string> */
    private static function strings(mixed $value): array
    {
        return array_map(self::str(...), self::asArray($value));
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
     * The response as the eval program writes it: objects as arrays.
     *
     * @param array<string, mixed> $response
     * @return array<mixed>
     */
    private static function wire(array $response): array
    {
        return self::asArray(json_decode(json_encode($response, JSON_THROW_ON_ERROR), true, 512, JSON_THROW_ON_ERROR));
    }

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
