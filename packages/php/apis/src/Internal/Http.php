<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;

/** The HTTP client of every call: GET, no redirects, a timeout over the whole request, and the retries of C-NET-3. */
final class Http
{
    public const VERSION = '0.1.0';
    private const LONGEST_MS = 2147483647; // a longer timeout is clamped: the value must fit a C int
    /** Waits before the first and the second retry, in seconds (C-NET-3). */
    private const WAITS = [1, 2];
    private const RETRY_STATUS = [502, 503, 504];
    /** Printable ASCII and not only spaces: curl sends a line break as it is, which starts another header (C-NET-2). */
    private const USER_AGENT = '/\A *[!-~][ -~]*\z/';
    private const SECONDS = '/\A[0-9]+\z/';
    private const DAY = 'Mon|Tue|Wed|Thu|Fri|Sat|Sun';
    private const DAY_LONG = 'Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday';
    private const MONTH = 'Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec';
    /** hh:mm:ss, with a leap second (RFC 9110, section 5.6.7). */
    private const TIME = '(?<time>(?:[01][0-9]|2[0-3]):[0-5][0-9]:(?:[0-5][0-9]|60))';
    /** The three forms of an HTTP date: `Sun, 06 Nov 1994`, `Sunday, 06-Nov-94` and `Sun Nov  6 1994`, each with GMT or without. */
    private const HTTP_DATES = [
        '/\A(?:' . self::DAY . '), (?<day>[0-9]{2}) (?<month>' . self::MONTH . ') (?<year>[0-9]{4}) ' . self::TIME . ' GMT\z/',
        '/\A(?:' . self::DAY_LONG . '), (?<day>[0-9]{2})-(?<month>' . self::MONTH . ')-(?<year>[0-9]{2}) ' . self::TIME . ' GMT\z/',
        '/\A(?:' . self::DAY . ') (?<month>' . self::MONTH . ') (?<day>[ 0-9][0-9]) ' . self::TIME . ' (?<year>[0-9]{4})\z/',
    ];

    /**
     * Test seam: answers a call without the network. Null in production.
     *
     * @var (\Closure(string, Client): Reply)|null
     */
    public static ?\Closure $transport = null;

    /**
     * The client of one call. A null base URL or User-Agent means the default. A timeout of 0 or less, or a base URL that is
     * not an absolute http or https URL with a host, is invalid_argument before any request (C-NET-2).
     */
    public static function client(
        string $fn,
        string $defaultUrl,
        ?string $baseUrl,
        int|float $timeout,
        ?string $userAgent,
    ): Client {
        // NAN passes `<= 0` and would reach curl as 0, which means no limit.
        if (\is_nan($timeout) || $timeout <= 0) {
            throw BrasilInterfaceApiException::badArgument($fn, 'timeout', 'C-NET-2', 'timeout must be above 0 seconds');
        }
        $url = $baseUrl ?? $defaultUrl;
        $url = \str_ends_with($url, '/') ? \substr($url, 0, -1) : $url;
        if (!self::isAbsoluteHttp($url)) {
            throw BrasilInterfaceApiException::badArgument($fn, 'baseUrl', 'C-NET-2', 'baseUrl must be an absolute http or https URL');
        }

        $agent = $userAgent ?? 'brasil-interface/' . self::VERSION;
        if ($agent === '' || \preg_match(self::USER_AGENT, $agent) !== 1) {
            throw BrasilInterfaceApiException::badArgument($fn, 'userAgent', 'C-NET-2', 'userAgent must be printable ASCII');
        }

        return new Client(
            $fn,
            $url,
            (int) \min(\ceil($timeout * 1000), self::LONGEST_MS),
            $agent,
        );
    }

    /**
     * An absolute http or https URL with a host, well formed (C-NET-2). FILTER_VALIDATE_URL refuses a URL with no host
     * (`https:host`, `https:///host`, `https://`) and a space in a host, but takes `http://h?` and `http://h#`, whose
     * query or fragment would swallow the path. So the characters are checked here too, with the scheme and the port.
     */
    private static function isAbsoluteHttp(string $url): bool
    {
        if (
            \preg_match('/\A[!-~]+\z/', $url) !== 1
            || \strpbrk($url, '?#') !== false
            || \filter_var($url, FILTER_VALIDATE_URL) === false
        ) {
            return false;
        }

        return \in_array(\strtolower((string) \parse_url($url, PHP_URL_SCHEME)), ['http', 'https'], true)
            && \parse_url($url, PHP_URL_PORT) !== 0;
    }

    /**
     * One GET with the C-NET-3 retries. Gives a 2xx or a 404 reply, and raises for any other status. A 400 raises
     * invalid_input when the call has a refusal (brasilApi.R2).
     */
    public static function get(Client $client, string $path, ?Refusal $refusal = null): Reply
    {
        $failure = self::attempt($client, $path, $refusal);
        for ($attempt = 0; !$failure instanceof Reply && isset(self::WAITS[$attempt]); $attempt++) {
            \sleep(self::WAITS[$attempt]);
            $failure = self::attempt($client, $path, $refusal);
        }
        if ($failure instanceof Reply) {
            return $failure;
        }

        throw $failure;
    }

    /**
     * The JSON of a 2xx reply: objects are stdClass, arrays are lists. A 404 raises not_found under $notFoundRule. With $keepNumbers each
     * number is read as its text (numbersAsText).
     */
    public static function getJson(
        Client $client,
        string $path,
        ?Refusal $refusal = null,
        bool $keepNumbers = false,
        string $notFoundRule = 'C-ERR-2',
    ): mixed {
        $reply = self::get($client, $path, $refusal);
        if ($reply->status === 404) {
            throw new BrasilInterfaceApiException(ApiErrorKind::NotFound, $client->fn, "{$client->fn}: HTTP 404", rule: $notFoundRule);
        }

        return \json_decode($keepNumbers ? self::numbersAsText($reply->body) : $reply->body);
    }

    /**
     * The body with each JSON number written as {"\u0001": "<its text>"}, so json_decode keeps the digits of 0.0000001
     * and of 1e-3 (brasilApi.R18). Only an object with that key is a number; a string never is.
     */
    public static function numbersAsText(string $body): string
    {
        // Null only when PCRE fails. The body then keeps bare numbers, and decimal() refuses them.
        return \preg_replace_callback(
            '/"(?:[^"\\\\]|\\\\.)*"?|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/',
            static fn(array $m): string => $m[0][0] === '"' ? $m[0] : '{"\\u0001":"' . $m[0] . '"}',
            $body,
        ) ?? $body;
    }

    /**
     * The record of a 2xx reply, or null for a 404 reply (C-NULL-1). Any other status raises (C-NET-3).
     *
     * @template T
     * @param \Closure(Item): T $read
     * @return T|null
     */
    public static function recordOr404(Client $client, string $path, \Closure $read, ?Refusal $refusal = null): mixed
    {
        $reply = self::get($client, $path, $refusal);

        return $reply->status === 404 ? null : $read(new Item($client->fn, \json_decode($reply->body)));
    }

    /** An upstream error: a status with no kind of its own, or a body outside the shape the rules give. */
    public static function upstream(string $fn, string $message): BrasilInterfaceApiException
    {
        return new BrasilInterfaceApiException(ApiErrorKind::Upstream, $fn, "{$fn}: {$message}", rule: 'C-ERR-2');
    }

    /**
     * One try. Gives the reply for a 2xx or a 404, a failure to retry for a network error, a timeout, or a 502
     * to 504, and raises for anything else.
     *
     * @return Reply|BrasilInterfaceApiException
     */
    private static function attempt(Client $client, string $path, ?Refusal $refusal): Reply|BrasilInterfaceApiException
    {
        try {
            $reply = self::send($client, $path);
        } catch (BrasilInterfaceApiException $e) {
            return $e;
        }
        if ($reply->status === 429) {
            throw new BrasilInterfaceApiException(
                ApiErrorKind::RateLimited,
                $client->fn,
                "{$client->fn}: HTTP 429",
                rule: 'C-ERR-2',
                retryAfter: self::retryAfterOf($reply->retryAfter),
            );
        }
        if (($reply->status >= 200 && $reply->status < 300) || $reply->status === 404) {
            return $reply;
        }
        if ($reply->status === 400 && $refusal !== null) {
            throw new BrasilInterfaceApiException(
                ApiErrorKind::InvalidInput,
                $client->fn,
                "{$client->fn}: refused by the service",
                rule: $refusal->rule,
                field: $refusal->field,
            );
        }
        $failure = self::upstream($client->fn, "HTTP {$reply->status}");
        if (\in_array($reply->status, self::RETRY_STATUS, true)) {
            return $failure;
        }

        throw $failure;
    }

    /** The request itself. Only a network error or a timeout is raised here; every status comes back. */
    private static function send(Client $client, string $path): Reply
    {
        $url = $client->baseUrl . $path;
        if (self::$transport !== null) {
            return (self::$transport)($url, $client);
        }

        return self::curl($client, $url);
    }

    /** One request with curl. The timeout covers the whole transfer, body included (C-NET-2); redirects are not followed (C-NET-6). */
    private static function curl(Client $client, string $url): Reply
    {
        $retryAfter = null;
        $curl = \curl_init($url);
        \curl_setopt_array($curl, [
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_FOLLOWLOCATION => false,
            CURLOPT_HTTPHEADER => ['accept: application/json'],
            CURLOPT_USERAGENT => $client->userAgent,
            CURLOPT_TIMEOUT_MS => $client->timeoutMs,
            CURLOPT_HEADERFUNCTION => static function (\CurlHandle $handle, string $line) use (&$retryAfter): int {
                if (\stripos($line, 'retry-after:') === 0) {
                    $retryAfter = \rtrim(\substr($line, 12), "\r\n");
                }

                return \strlen($line);
            },
        ]);
        $body = \curl_exec($curl);
        if (!\is_string($body)) {
            $kind = \curl_errno($curl) === CURLE_OPERATION_TIMEDOUT ? ApiErrorKind::Timeout : ApiErrorKind::Network;
            throw new BrasilInterfaceApiException($kind, $client->fn, "{$client->fn}: {$kind->value}", rule: 'C-ERR-2');
        }

        return new Reply(\curl_getinfo($curl, CURLINFO_RESPONSE_CODE), $body, $retryAfter);
    }

    /** Seconds a Retry-After header asks for, as seconds or as a date (C-NET-3); null for text in neither. A date in the past gives 0. */
    private static function retryAfterOf(?string $header): ?int
    {
        if ($header === null) {
            return null;
        }
        $text = \trim($header, " \t");
        if (\preg_match(self::SECONDS, $text) === 1) {
            return (int) $text;
        }
        $at = self::httpDate($text);

        return $at === null ? null : \max(0, $at - \time());
    }

    /**
     * The instant of an HTTP date in one of its three forms, read in UTC from its fields: no locale, no default time zone.
     * An impossible date (`Sun, 31 Feb 2027`) is null, not a rolled-over day.
     */
    private static function httpDate(string $text): ?int
    {
        foreach (self::HTTP_DATES as $form) {
            if (\preg_match($form, $text, $m) !== 1) {
                continue;
            }
            $year = (int) $m['year'];
            if (\strlen($m['year']) === 2) {
                $year = self::fullYear($year);
            }
            $month = (int) \array_search($m['month'], \explode('|', self::MONTH), true) + 1;
            $day = (int) $m['day'];
            if (!\checkdate($month, $day, $year)) {
                return null;
            }
            [$hour, $minute, $second] = \array_map('intval', \explode(':', $m['time']));

            return (int) \gmmktime($hour, $minute, $second, $month, $day, $year);
        }

        return null;
    }

    /** A two-digit year is in this century, or in the last one when that would be over 50 years ahead (C-NET-3). */
    private static function fullYear(int $year): int
    {
        $now = (int) \gmdate('Y');
        $near = $now - $now % 100 + $year;

        return $near > $now + 50 ? $near - 100 : $near;
    }
}
