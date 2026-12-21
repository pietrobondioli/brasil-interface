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
    private const HTTP_DATE = '/\A[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT\z/';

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
        if ($timeout <= 0) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidArgument, $fn, "{$fn}: timeout must be above 0 seconds");
        }
        $url = $baseUrl ?? $defaultUrl;
        $url = \str_ends_with($url, '/') ? \substr($url, 0, -1) : $url;
        if (!self::isAbsoluteHttp($url)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidArgument, $fn, "{$fn}: baseUrl must be an absolute http or https URL");
        }

        $agent = $userAgent ?? 'brasil-interface/' . self::VERSION;
        if ($agent === '' || \preg_match(self::USER_AGENT, $agent) !== 1) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidArgument, $fn, "{$fn}: userAgent must be printable ASCII");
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
     * (`https:host`, `https:///host`, `https://`) and a space in a host, so only the scheme and the port are checked here.
     */
    private static function isAbsoluteHttp(string $url): bool
    {
        if (\preg_match('/\A[!-~]+\z/', $url) !== 1 || \filter_var($url, FILTER_VALIDATE_URL) === false) {
            return false;
        }

        return \in_array(\strtolower((string) \parse_url($url, PHP_URL_SCHEME)), ['http', 'https'], true)
            && \parse_url($url, PHP_URL_PORT) !== 0;
    }

    /** One GET with the C-NET-3 retries. Gives a 2xx or a 404 reply, and raises for any other status. */
    public static function get(Client $client, string $path): Reply
    {
        $failure = self::attempt($client, $path);
        for ($attempt = 0; !$failure instanceof Reply && isset(self::WAITS[$attempt]); $attempt++) {
            \sleep(self::WAITS[$attempt]);
            $failure = self::attempt($client, $path);
        }
        if ($failure instanceof Reply) {
            return $failure;
        }

        throw $failure;
    }

    /** The JSON of a 2xx reply: objects are stdClass, arrays are lists. A 404 raises not_found. */
    public static function getJson(Client $client, string $path): mixed
    {
        $reply = self::get($client, $path);
        if ($reply->status === 404) {
            throw new BrasilInterfaceApiException(ApiErrorKind::NotFound, $client->fn, "{$client->fn}: HTTP 404");
        }

        return \json_decode($reply->body);
    }

    /** An upstream error: a status with no kind of its own, or a body outside the shape the rules give. */
    public static function upstream(string $fn, string $message): BrasilInterfaceApiException
    {
        return new BrasilInterfaceApiException(ApiErrorKind::Upstream, $fn, "{$fn}: {$message}");
    }

    /**
     * One try. Gives the reply for a 2xx or a 404, a failure to retry for a network error, a timeout, or a 502
     * to 504, and raises for anything else.
     *
     * @return Reply|BrasilInterfaceApiException
     */
    private static function attempt(Client $client, string $path): Reply|BrasilInterfaceApiException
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
                self::retryAfterOf($reply->retryAfter),
            );
        }
        if (($reply->status >= 200 && $reply->status < 300) || $reply->status === 404) {
            return $reply;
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
                    $retryAfter = \trim(\substr($line, 12));
                }

                return \strlen($line);
            },
        ]);
        $body = \curl_exec($curl);
        if (!\is_string($body)) {
            $kind = \curl_errno($curl) === CURLE_OPERATION_TIMEDOUT ? ApiErrorKind::Timeout : ApiErrorKind::Network;
            throw new BrasilInterfaceApiException($kind, $client->fn, "{$client->fn}: {$kind->value}");
        }

        return new Reply(\curl_getinfo($curl, CURLINFO_RESPONSE_CODE), $body, $retryAfter);
    }

    /** Seconds a Retry-After header asks for, in either form (C-NET-3); null for text in neither form. A past date gives 0. */
    private static function retryAfterOf(?string $header): ?int
    {
        if ($header === null) {
            return null;
        }
        if (\preg_match(self::SECONDS, $header) === 1) {
            return (int) $header;
        }
        if (\preg_match(self::HTTP_DATE, $header) !== 1) {
            return null;
        }

        return \max(0, (int) \strtotime($header) - \time());
    }
}
