<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Ibge;
use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Reply;
use BrasilInterface\Apis\Internal\Respond;
use PHPUnit\Framework\TestCase;

/** The client options, the retries and Retry-After forms of C-NET-2, C-NET-3, with the transport seam so no request leaves the test. */
final class HttpTest extends TestCase
{
    protected function tearDown(): void
    {
        Http::$transport = null;
    }

    public function testAnAbsoluteHttpOrHttpsBaseUrlIsKeptWithoutItsFinalSlash(): void
    {
        self::assertSame('https://api.example', Http::client('x.y', 'https://d', 'https://api.example/', 10, null)->baseUrl);
        self::assertSame('http://127.0.0.1:9/a', Http::client('x.y', 'https://d', 'http://127.0.0.1:9/a', 10, null)->baseUrl);
        self::assertSame('HTTPS://api.example', Http::client('x.y', 'https://d', 'HTTPS://api.example', 10, null)->baseUrl);
        self::assertSame('https://d', Http::client('x.y', 'https://d/', null, 10, null)->baseUrl);
    }

    /** @return iterable<string, array{string}> */
    public static function badBaseUrls(): iterable
    {
        yield 'empty' => [''];
        yield 'no scheme' => ['api.example'];
        yield 'relative path' => ['/api'];
        yield 'another scheme' => ['ftp://api.example'];
        yield 'scheme only' => ['https:'];
        yield 'no host' => ['https://'];
        yield 'no host, slash' => ['https:///'];
        yield 'scheme and path, no authority' => ['https:host'];
        yield 'empty host after the slash' => ['https:///host'];
        yield 'unparsable' => ['https://exa mple'];
        yield 'a port of 0' => ['https://api.example:0'];
        yield 'another scheme that parses' => ['mailto:x@example.com'];
        yield 'an empty query' => ['http://h?'];
        yield 'a query' => ['https://api.example/a?b=1'];
        yield 'an empty fragment' => ['http://h#'];
        yield 'a fragment' => ['https://api.example/a#x'];
        yield 'user info' => ['https://user@api.example'];
        yield 'user info with a password' => ['https://user:secret@api.example'];
        yield 'a backslash in the path' => ['http://127.0.0.1:1/a\\b'];
        yield 'a percent in the host' => ['https://api%41.example'];
        yield 'a dot segment' => ['https://api.example/a/../b'];
        yield 'an encoded dot segment' => ['https://api.example/%2e/b'];
        yield 'a port with a leading zero' => ['https://api.example:08'];
        yield 'a port above 65535' => ['https://api.example:65536'];
        yield 'a bracketed host that is no IPv6 address' => ['http://[abc]:80'];
        yield 'text after an IPv6 literal' => ['http://[::1]x:80'];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('badBaseUrls')]
    public function testAnyOtherBaseUrlIsInvalidArgumentBeforeAnyRequest(string $url): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        try {
            Ibge::listStates(baseUrl: $url);
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::InvalidArgument, $e->kind);
            self::assertSame('ibge.listStates', $e->function);
            self::assertSame('baseUrl', $e->field);
        }
    }

    public function testTheUserAgentIsPrintableAsciiWithoutABreak(): void
    {
        self::assertSame(' x/1', Http::client('x.y', 'https://d', null, 1, ' x/1')->userAgent);
        foreach ([' ', "a\nb", "\u{e9}", ''] as $agent) {
            try {
                Http::client('x.y', 'https://d', null, 1, $agent);
                self::fail('expected invalid_argument');
            } catch (BrasilInterfaceApiException $e) {
                self::assertSame(ApiErrorKind::InvalidArgument, $e->kind);
                self::assertSame('userAgent', $e->field);
            }
        }
    }

    public function testAnUnparsableButPrintableUrlIsInvalid(): void
    {
        $this->expectRejectionOf(ApiErrorKind::InvalidArgument, fn() => Http::client('x.y', 'https://d', 'https://[::1', 1, null));
    }

    /**
     * Every path through client(): the default or the given base URL, with or without a final slash, and the default
     * or a given User-Agent. Coverage counts these paths, not only each decision.
     *
     * @return iterable<string, array{?string, ?string, string}>
     */
    public static function clientPaths(): iterable
    {
        yield 'default url, default agent' => [null, null, 'https://d'];
        yield 'default url with a slash, given agent' => [null, 'x/1', 'https://d'];
        yield 'given url without a slash, default agent' => ['https://api.example', null, 'https://api.example'];
        yield 'given url with a slash, given agent' => ['https://api.example/', 'x/1', 'https://api.example'];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('clientPaths')]
    public function testEveryPathThroughClient(?string $baseUrl, ?string $agent, string $url): void
    {
        $client = Http::client('x.y', 'https://d', $baseUrl, 1, $agent);
        self::assertSame($url, $client->baseUrl);
        self::assertSame($agent ?? 'brasil-interface/' . Http::VERSION, $client->userAgent);
    }

    /** @return iterable<string, array{?string, ?string, int|float}> */
    public static function refusedClientPaths(): iterable
    {
        yield 'bad timeout' => ['https://api.example', null, 0];
        yield 'bad url, default agent' => ['ftp://api.example', null, 1];
        yield 'bad url, given agent' => ['mailto:x@example.com', 'x/1', 1];
        yield 'good url, bad agent' => ['https://api.example', "a\nb", 1];
        yield 'bad url and bad agent' => ['https://api.example:0', "\u{e9}", 1];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('refusedClientPaths')]
    public function testEveryRefusalOfClient(?string $baseUrl, ?string $agent, int|float $timeout): void
    {
        $this->expectRejectionOf(ApiErrorKind::InvalidArgument, fn() => Http::client('x.y', 'https://d', $baseUrl, $timeout, $agent));
    }

    public function testATimeoutMustBeAboveZeroAndIsClamped(): void
    {
        foreach ([0, -1, 0.0, NAN] as $timeout) {
            try {
                Http::client('x.y', 'https://d', null, $timeout, null);
                self::fail('expected invalid_argument');
            } catch (BrasilInterfaceApiException $e) {
                self::assertSame(ApiErrorKind::InvalidArgument, $e->kind);
                self::assertSame('timeout', $e->field);
            }
        }
        self::assertSame(2147483647, Http::client('x.y', 'https://d', null, 1.0e12, null)->timeoutMs);
        self::assertSame(2147483647, Http::client('x.y', 'https://d', null, INF, null)->timeoutMs);
        self::assertSame(1500, Http::client('x.y', 'https://d', null, 1.5, null)->timeoutMs);
        self::assertSame('brasil-interface/' . Http::VERSION, Http::client('x.y', 'https://d', null, 1, null)->userAgent);
    }

    /** @return iterable<string, array{?string, ?int}> */
    public static function retryAfterForms(): iterable
    {
        yield 'seconds' => ['5', 5];
        yield 'zero seconds' => ['0', 0];
        yield 'garbage' => ['soon', null];
        yield 'no header' => [null, null];
        yield 'date without padding' => ['Mon, 1 Jan 2020 00:00:00 GMT', null];
        yield 'past date' => ['-3600', 0];
        yield 'future date' => ['+3600', 3600];
        yield 'a date 30 s ahead' => ['+30', 30];
        yield 'rfc 850 form, past' => ['Sunday, 06-Nov-94 08:49:37 GMT', 0];
        yield 'asctime form, past' => ['Sun Nov  6 08:49:37 1994', 0];
        yield 'asctime form with a zero-padded day' => ['Sun Nov 06 08:49:37 1994', 0];
        yield 'a leap second is refused' => ['Sun, 06 Nov 1994 08:49:60 GMT', null];
        yield 'a 29 February in a common year' => ['Sun, 29 Feb 2027 08:49:37 GMT', null];
        yield 'hour 25' => ['Sun, 06 Nov 1994 25:00:00 GMT', null];
        yield 'minute 60' => ['Sun, 06 Nov 1994 08:60:00 GMT', null];
        yield 'the cap, 2147483647' => ['2147483647', 2147483647];
        yield 'one above the cap' => ['2147483648', null];
        yield 'more digits than a long' => ['99999999999999999999', null];
        yield 'a date beyond the cap' => ['Fri, 31 Dec 9999 23:59:59 GMT', null];
        yield 'spaces and tabs around the value' => ["\t Sun, 06 Nov 1994 08:49:37 GMT \t", 0];
        yield 'lower-case month' => ['Sun, 06 nov 1994 08:49:37 GMT', null];
        yield 'no GMT' => ['Sun, 06 Nov 1994 08:49:37', null];
        yield 'year 0000' => ['Sun, 06 Nov 0000 08:49:37 GMT', null];
        yield 'impossible day' => ['Sun, 31 Feb 2027 08:49:37 GMT', null];
        yield 'impossible hour' => ['Sun, 06 Nov 1994 24:00:00 GMT', null];
        yield 'unknown month' => ['Sun, 06 Foo 1994 08:49:37 GMT', null];
        yield 'unknown day name' => ['Xyz, 06 Nov 1994 08:49:37 GMT', null];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('retryAfterForms')]
    public function testRetryAfterInEachForm(?string $header, ?int $seconds): void
    {
        // A date is built now, not when the data provider runs, so the seconds left stay right.
        if (in_array($header, ['-3600', '+3600', '+30'], true)) {
            $header = gmdate('D, d M Y H:i:s \G\M\T', time() + (int) $header);
        }
        Http::$transport = static fn(): Reply => new Reply(429, '', $header);
        try {
            Ibge::listStates(baseUrl: 'https://api.example');
            self::fail('expected rate_limited');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::RateLimited, $e->kind);
            if ($seconds === null) {
                self::assertNull($e->retryAfter);
            } else {
                self::assertLessThanOrEqual(2, abs($seconds - (int) $e->retryAfter));
            }
        }
    }

    /** A two-digit year is this century, or the last one when this one is more than 50 years ahead (C-NET-3). */
    public function testATwoDigitYearIsThisCenturyOrTheLastOne(): void
    {
        $now = (int) gmdate('Y');
        $header = static fn(int $years): string => sprintf('Sunday, 06-Nov-%02d 08:49:37 GMT', ($now + $years) % 100);
        $fiftyAhead = new \DateTimeImmutable(sprintf('%d-11-06 08:49:37 UTC', $now + 50));
        self::assertEqualsWithDelta($fiftyAhead->getTimestamp() - time(), $this->rateLimitedWith($header(50)), 2);
        self::assertSame(0, $this->rateLimitedWith($header(51)));
    }

    /** Only the fields of the date count, never the default time zone (C-NET-3). */
    public function testTheDefaultTimeZoneDoesNotChangeARetryAfterDate(): void
    {
        $header = gmdate('D, d M Y H:i:s \G\M\T', time() + 3600);
        $zone = date_default_timezone_get();
        try {
            foreach (['Pacific/Kiritimati', 'America/Sao_Paulo'] as $tz) {
                date_default_timezone_set($tz);
                self::assertEqualsWithDelta(3600, $this->rateLimitedWith($header), 2);
            }
        } finally {
            date_default_timezone_set($zone);
        }
    }

    public function testRateLimitedWithAHugeRetryAfterStillGivesRateLimited(): void
    {
        Http::$transport = static fn(): Reply => new Reply(429, '', '99999999999999999999');
        $this->expectRejectionOf(ApiErrorKind::RateLimited, fn() => Ibge::listStates(baseUrl: 'https://api.example'));
    }

    public function testStatusesFollowTheRules(): void
    {
        $client = Http::client('x.y', 'https://d', 'https://api.example', 10, null);
        Http::$transport = static fn(): Reply => new Reply(200, '[1,2]', null);
        self::assertSame([1, 2], Http::getJson($client, '/a'));

        Http::$transport = static fn(): Reply => new Reply(404, '{}', null);
        $this->expectRejectionOf(ApiErrorKind::NotFound, fn() => Http::getJson($client, '/a'));

        Http::$transport = static fn(): Reply => new Reply(100, '', null);
        $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Http::getJson($client, '/a'));

        Http::$transport = static fn(): Reply => new Reply(500, '', null);
        $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Http::getJson($client, '/a'));
    }

    public function testARetryableStatusIsRetriedThenAnswered(): void
    {
        $calls = 0;
        Http::$transport = static function () use (&$calls): Reply {
            $calls++;

            return $calls === 1 ? new Reply(503, '', null) : new Reply(200, '[]', null);
        };
        $client = Http::client('x.y', 'https://d', 'https://api.example', 10, null);
        self::assertSame([], Http::getJson($client, '/a'));
        self::assertSame(2, $calls);
    }

    public function testANetworkFailureIsRetriedTwiceThenRaised(): void
    {
        $calls = 0;
        Http::$transport = static function () use (&$calls): never {
            $calls++;

            throw new BrasilInterfaceApiException(ApiErrorKind::Timeout, 'x.y', 'x.y: timeout');
        };
        $client = Http::client('x.y', 'https://d', 'https://api.example', 10, null);
        $this->expectRejectionOf(ApiErrorKind::Timeout, fn() => Http::getJson($client, '/a'));
        self::assertSame(3, $calls);
    }

    public function testRespondCrashesOnAnUnknownFunction(): void
    {
        self::assertArrayHasKey('crash', Respond::line('{"fn":"nope.nope"}'));
        self::assertArrayHasKey('crash', Respond::line('{"fn":5}'));
    }

    /** An identifier that is not valid UTF-8 is invalid_input before any request, and the cap runs first (DEC-342, DEC-345). */
    public function testAnIdentifierThatIsNotUtf8IsInvalidInputBeforeAnyRequest(): void
    {
        $this->expectRejectionOf(ApiErrorKind::InvalidInput, fn() => Ibge::getMunicipality("\xED\xA0\x80"));
        $this->expectRejectionOf(ApiErrorKind::InvalidInput, fn() => Ibge::getCnae("\xff"));
        $this->expectRejectionOf(ApiErrorKind::InvalidInput, fn() => Ibge::getCnae(str_repeat("\xff", 256)));
        try {
            Ibge::getCnae(str_repeat("\xff", 257));
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::InvalidArgument, $e->kind);
            self::assertSame('ibge.R2', $e->rule);
        }
    }

    /** The scheme and the host are ASCII; no Unicode case folding (DEC-349). */
    public function testTheSchemeIsAsciiLettersInAnyCaseAndNotFolded(): void
    {
        self::assertSame('Http://api.example', Http::client('x.y', 'https://d', 'Http://api.example', 10, null)->baseUrl);
        foreach (["htt\u{17F}s://api.example", "https://\u{212A}.example", "https://api.example/\u{17F}"] as $url) {
            $this->expectRejectionOf(ApiErrorKind::InvalidArgument, fn() => Ibge::listStates(baseUrl: $url));
        }
    }

    /** A host may hold an underscore, and an IPv6 literal in brackets is accepted (DEC-350). */
    public function testAnUnderscoreHostAndAnIpv6LiteralAreAccepted(): void
    {
        self::assertSame('http://my_host.example:8080', Http::client('x.y', 'https://d', 'http://my_host.example:8080', 10, null)->baseUrl);
        self::assertSame('http://[::1]:8080', Http::client('x.y', 'https://d', 'http://[::1]:8080', 10, null)->baseUrl);
    }

    /** The user info is refused, and the message does not show it (DEC-348). */
    public function testUserInfoIsRefusedAndNeverShown(): void
    {
        try {
            Ibge::listStates(baseUrl: 'https://user:secret@api.example');
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::InvalidArgument, $e->kind);
            self::assertStringNotContainsString('secret', $e->getMessage());
            self::assertStringNotContainsString('user', $e->getMessage());
        }
    }

    /** A byte order mark is kept, so the body is not JSON and is upstream (DEC-341). */
    public function testAByteOrderMarkIsUpstream(): void
    {
        Http::$transport = static fn(): Reply => new Reply(200, "\xEF\xBB\xBF[]", null);
        $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Ibge::listStates(baseUrl: 'https://api.example'));
    }

    /**
     * A PCRE failure on the number pass is upstream, not a null value. PCRE keeps a JIT-compiled pattern for the rest of the
     * process, and its depth limit does not apply to JIT, so this runs in a fresh process with JIT off and a depth limit of 1.
     */
    #[\PHPUnit\Framework\Attributes\RunInSeparateProcess]
    public function testAPcreFailureOnTheNumberPassIsUpstream(): void
    {
        $jit = ini_get('pcre.jit');
        $depth = ini_get('pcre.recursion_limit');
        Http::$transport = static fn(): Reply => new Reply(200, '[{"data":"01/01/2024","valor":"0.42"}]', null);
        $client = Http::client('x.y', 'https://d', 'https://api.example', 10, null);
        ini_set('pcre.jit', '0');
        ini_set('pcre.recursion_limit', '1');
        try {
            $this->expectRejectionOf(ApiErrorKind::Upstream, fn() => Http::getJson($client, '/series', null, true));
        } finally {
            ini_set('pcre.jit', $jit);
            ini_set('pcre.recursion_limit', $depth);
        }
    }

    /** A date is counted from the clock it is given: 30 s ahead is 30, a date in the past is 0 (C-NET-3). */
    public function testARetryAfterDateIsCountedFromTheGivenClock(): void
    {
        $now = 1_800_000_000;
        self::assertSame(30, Http::retryAfterOf(gmdate('D, d M Y H:i:s \G\M\T', $now + 30), $now));
        self::assertSame(0, Http::retryAfterOf(gmdate('D, d M Y H:i:s \G\M\T', $now - 30), $now));
    }

    /** A host limit of -1 (no limit) is kept as it is, and the number pass still reads its numbers. */
    public function testTheNumberPassKeepsAHostLimitOfMinusOne(): void
    {
        $limit = \ini_get('pcre.backtrack_limit');
        \ini_set('pcre.backtrack_limit', '-1');
        try {
            self::assertSame('{"n":"1"}', Http::numbersAsText('1', 'n'));
            self::assertSame('-1', \ini_get('pcre.backtrack_limit'));
        } finally {
            \ini_set('pcre.backtrack_limit', $limit);
        }
    }

    /** The retryAfter of a 429 whose Retry-After header is `$header`. */
    private function rateLimitedWith(string $header): ?int
    {
        Http::$transport = static fn(): Reply => new Reply(429, '', $header);
        try {
            Ibge::listStates(baseUrl: 'https://api.example');
        } catch (BrasilInterfaceApiException $e) {
            return $e->retryAfter;
        }
        self::fail('expected rate_limited');
    }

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
