<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Internal\Client;
use BrasilInterface\Apis\Internal\Http;
use PHPUnit\Framework\TestCase;

/**
 * The curl path against a local PHP server (router.php): a redirect is not followed, a Retry-After header is read,
 * a slow answer times out, and a closed port is a network error. No request leaves the machine.
 */
final class CurlTest extends TestCase
{
    /** @var resource|null */
    private static $server = null;
    /** @var array<int, resource> */
    private static array $pipes = [];
    private static string $root = '';

    public static function tearDownAfterClass(): void
    {
        if (self::$server !== null) {
            fclose(self::$pipes[0]);
            proc_terminate(self::$server); // php -S does not stop when its stdin closes
            proc_close(self::$server);
            self::$server = null;
        }
    }

    public function testARedirectIsNotFollowed(): void
    {
        $this->expectKind(ApiErrorKind::Upstream, fn() => Http::getJson($this->client(), '/redirect'));
    }

    public function testARetryAfterHeaderIsReadFromTheReply(): void
    {
        try {
            Http::getJson($this->client(), '/limited');
            self::fail('expected rate_limited');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::RateLimited, $e->kind);
            self::assertSame(9, $e->retryAfter);
        }
    }

    public function testAnAnswerOfNoBodyIsAnEmptyList(): void
    {
        self::assertSame([], Http::getJson($this->client(), '/ok'));
    }

    public function testASlowAnswerTimesOut(): void
    {
        $client = Http::client('x.y', 'https://d', self::root(), 0.2, null);
        $this->expectKind(ApiErrorKind::Timeout, fn() => Http::getJson($client, '/slow'));
    }

    public function testAClosedPortIsANetworkError(): void
    {
        $client = Http::client('x.y', 'https://d', 'http://127.0.0.1:1', 1, null);
        $this->expectKind(ApiErrorKind::Network, fn() => Http::getJson($client, '/ok'));
    }

    private function client(): Client
    {
        return Http::client('x.y', 'https://d', self::root(), 5, null);
    }

    /** The URL of the router server, started on first use on a free port. */
    private static function root(): string
    {
        if (self::$root === '') {
            $probe = stream_socket_server('tcp://127.0.0.1:0');
            if ($probe === false) {
                self::fail('no free port');
            }
            $name = (string) stream_socket_get_name($probe, false);
            $port = (int) substr($name, (int) strrpos($name, ':') + 1);
            fclose($probe);
            $server = proc_open(
                [PHP_BINARY, '-S', "127.0.0.1:{$port}", __DIR__ . '/router.php'],
                [0 => ['pipe', 'r'], 1 => ['file', '/dev/null', 'w'], 2 => ['file', '/dev/null', 'w']],
                self::$pipes,
                __DIR__,
                ['PHP_CLI_SERVER_WORKERS' => '4'],
            );
            if (!is_resource($server)) {
                self::fail('the router server did not start');
            }
            self::$server = $server;
            self::$root = "http://127.0.0.1:{$port}";
            for ($try = 0; $try < 100; $try++) {
                $sock = @fsockopen('127.0.0.1', $port);
                if ($sock !== false) {
                    fclose($sock);

                    break;
                }
                usleep(50000);
            }
        }

        return self::$root;
    }

    private function expectKind(ApiErrorKind $kind, \Closure $call): void
    {
        try {
            $call();
            self::fail("expected {$kind->value}");
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame($kind, $e->kind);
        }
    }
}
