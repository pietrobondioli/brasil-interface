<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Internal\Http;
use PHPUnit\Framework\TestCase;

/** The curl tests against a local `php -S` server: the body limit, the statuses that are read, the stalls, cut bodies and request targets (DEC-340, DEC-341, C-NET-3). */
final class HttpServerTest extends TestCase
{
    protected function tearDown(): void
    {
        Http::$transport = null;
    }

    /** The body limit and the UTF-8 rule of a 2xx or 404 reply, through curl and a loopback server (DEC-340, DEC-341). */
    public function testABodyOverTheLimitOn2xxIsUpstreamWithoutRetry(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base, 10, null);
        $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Http::getJson($client, '/big200'));
        self::assertSame(1, self::hits('/big200'));
    }

    public function testABodyOfExactlyTheLimitIsRead(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base, 10, null);
        self::assertSame(33554432, strlen(Http::get($client, '/exact200')->body));
    }

    /** A valid JSON reply above the old 10 MiB limit, under the new one, is returned in full (DEC-340). */
    public function testAValidJsonReplyOf11MibIsReturnedInFull(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base, 10, null);
        // The body is `["` + 11 MiB + `"]`.
        self::assertSame(11 * 1048576 + 4, strlen(Http::get($client, '/json11')->body));
    }

    public function testA404BodyIsReadWithTheSameLimit(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base, 10, null);
        $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Http::getJson($client, '/big404'));
        $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Http::getJson($client, '/bad404'));
        self::assertSame(1, self::hits('/big404'));
    }

    public function testA2xxBodyThatIsNotUtf8IsUpstreamWithoutRetry(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base, 10, null);
        $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Http::getJson($client, '/bad200'));
        self::assertSame(1, self::hits('/bad200'));
    }

    public function testAnotherStatusDoesNotReadItsBody(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base, 10, null);
        $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Http::getJson($client, '/big500'));
        self::assertSame(1, self::hits('/big500'));
    }

    /** A base URL with the characters an HTTP library refuses is accepted and sent percent-encoded (DEC-348). */
    public function testRefusedUrlCharsAreSentPercentEncoded(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base . '/a"<>^`{|}[]b', 10, null);
        Http::get($client, '/x');
        self::assertSame('/a%22%3C%3E%5E%60%7B%7C%7D%5B%5Db/x', self::lastTarget());
    }

    /** A 429 or a 500 whose body stalls is decided by its status once the headers are in (DEC-340). */
    public function testAStalledBodyOfA429Or500IsDecidedByItsStatusAtOnce(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base, 10, null);
        $started = microtime(true);
        $this->expectRejectionOf(ApiErrorKind::RateLimited, fn() => Http::get($client, '/stall429'));
        $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Http::get($client, '/stall500'));
        self::assertLessThan(2.0, microtime(true) - $started);
        self::assertSame(1, self::hits('/stall429'));
        self::assertSame(1, self::hits('/stall500'));
    }

    /** A body cut before its Content-Length is a network error, retried twice (C-NET-3). */
    public function testABodyCutBeforeItsLengthIsNetworkAfterRetries(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base, 10, null);
        $this->expectRejectionOf(ApiErrorKind::Network, fn() => Http::get($client, '/cut200'));
        self::assertSame(3, self::hits('/cut200'));
    }

    /** Two Retry-After headers give no wait (DEC-343). */
    public function testTwoRetryAfterHeadersGiveNoWait(): void
    {
        $client = Http::client('x.y', 'https://d', self::$base, 10, null);
        try {
            Http::get($client, '/retry2');
            self::fail('expected rate_limited');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::RateLimited, $e->kind);
            self::assertNull($e->retryAfter);
        }
    }

    /** The underscore host reaches the network; the name needs the resolver to map it to loopback, so skipped otherwise. */
    public function testAnUnderscoreHostIsRequested(): void
    {
        if (gethostbyname('my_host.localhost') !== '127.0.0.1') {
            self::markTestSkipped('my_host.localhost does not resolve to loopback here');
        }
        $client = Http::client('x.y', 'https://d', 'http://my_host.localhost:' . self::$port, 10, null);
        self::assertSame('ok', Http::get($client, '/ok')->body);
    }

    /** Server for the curl tests: `php -S` on loopback with a router that logs each target (see the router below). */
    private static string $base = '';

    private static int $port = 0;

    private static string $dir = '';

    /** @var resource|null */
    private static $server = null;

    public static function setUpBeforeClass(): void
    {
        self::$dir = sys_get_temp_dir() . '/bi-http-' . bin2hex(random_bytes(6));
        mkdir(self::$dir);
        file_put_contents(self::$dir . '/router.php', self::ROUTER);
        $probe = stream_socket_server('tcp://127.0.0.1:0');
        if ($probe === false) {
            self::fail('no loopback port');
        }
        self::$port = (int) parse_url((string) stream_socket_get_name($probe, false), PHP_URL_PORT);
        fclose($probe);
        self::$base = 'http://127.0.0.1:' . self::$port;
        $server = proc_open(
            [PHP_BINARY, '-S', '127.0.0.1:' . self::$port, self::$dir . '/router.php'],
            [0 => ['file', '/dev/null', 'r'], 1 => ['file', '/dev/null', 'w'], 2 => ['file', '/dev/null', 'w']],
            $pipes,
            null,
            ['BI_LOG' => self::$dir . '/requests.log', 'PHP_CLI_SERVER_WORKERS' => '4'],
        );
        if ($server === false) {
            self::fail('the loopback server did not start');
        }
        self::$server = $server;
        for ($i = 0; $i < 100; $i++) {
            $conn = @fsockopen('127.0.0.1', self::$port);
            if ($conn !== false) {
                fclose($conn);

                return;
            }
            usleep(50000);
        }
        self::fail('the loopback server did not start');
    }

    public static function tearDownAfterClass(): void
    {
        if (is_resource(self::$server)) {
            proc_terminate(self::$server);
            proc_close(self::$server);
        }
        @unlink(self::$dir . '/requests.log');
        @unlink(self::$dir . '/router.php');
        @rmdir(self::$dir);
    }

    protected function setUp(): void
    {
        @unlink(self::$dir . '/requests.log');
    }

    /** How many times the router got this target. */
    private static function hits(string $target): int
    {
        $lines = @file(self::$dir . '/requests.log', FILE_IGNORE_NEW_LINES);
        $log = $lines === false ? [] : $lines;

        return count(array_filter($log, static fn(string $line): bool => $line === $target));
    }

    private static function lastTarget(): string
    {
        $lines = @file(self::$dir . '/requests.log', FILE_IGNORE_NEW_LINES);
        $log = $lines === false ? [] : $lines;

        return (string) end($log);
    }

    private const ROUTER = <<<'PHP'
        <?php
        file_put_contents((string) getenv('BI_LOG'), $_SERVER['REQUEST_URI'] . "\n", FILE_APPEND);
        $path = (string) parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
        $big = str_repeat('a', 33554433);
        if (\in_array($path, ['/stall429', '/stall500'], true)) {
            http_response_code($path === '/stall429' ? 429 : 500);
            header('Retry-After: 7');
            flush();
            sleep(3);

            return true;
        }
        if ($path === '/cut200') {
            header('Content-Length: 100');
            echo 'short';

            return true;
        }
        if ($path === '/retry2') {
            http_response_code(429);
            header('Retry-After: 5', false);
            header('Retry-After: 9', false);

            return true;
        }
        $reply = match ($path) {
            '/exact200' => [200, str_repeat('a', 33554432)],
            '/json11' => [200, '["' . str_repeat('a', 11 * 1048576) . '"]'],
            '/big200' => [200, $big],
            '/big404' => [404, $big],
            '/big500' => [500, $big],
            '/bad200' => [200, "\xff"],
            '/bad404' => [404, "\xff"],
            '/ok' => [200, 'ok'],
            default => [404, '{}'],
        };
        http_response_code($reply[0]);
        echo $reply[1];
        return true;
        PHP;

    private function expectRejectionOf(ApiErrorKind $kind, \Closure $call): void
    {
        try {
            $call();
            self::fail("expected {$kind->value}");
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame($kind, $e->kind);
        }
    }
}
