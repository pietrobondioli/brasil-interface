<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Generated\Registry;
use Throwable;

/** One eval request line (tools/conformance/PROTOCOL.md) to its response. Only BrasilInterfaceApiException is `error`. */
final class Respond
{
    /** @return array<string, mixed> */
    public static function line(string $line): array
    {
        try {
            // Objects stay objects: an array here is a JSON list, which is not a record or an options object (C-OPT-1).
            $req = \json_decode($line, false, 512, JSON_THROW_ON_ERROR);
            $fn = $req instanceof \stdClass ? ($req->fn ?? null) : null;
            $args = $req instanceof \stdClass ? ($req->args ?? []) : [];
            if (!$req instanceof \stdClass || !\is_string($fn) || !\is_array($args)) {
                throw new \LogicException('malformed request');
            }

            return ['returns' => Registry::call($fn, $args, self::optionsOf($fn, $req))];
        } catch (BrasilInterfaceApiException $e) {
            $error = [
                'kind' => $e->kind->value,
                'function' => $e->function,
                'message' => $e->getMessage(),
                'rule' => $e->rule,
                'field' => $e->field,
            ];
            if ($e->retryAfter !== null) {
                $error['retryAfter'] = $e->retryAfter;
            }

            return ['error' => $error];
        } catch (Throwable $e) {
            return ['crash' => $e::class . ': ' . $e->getMessage()];
        }
    }

    /**
     * The options of a request (C-OPT-1): an object whose keys the function declares. A missing or null `options` is {},
     * a list, a string or a number is invalid_argument naming `options`, and an undeclared key names itself. A null option
     * value is not given (DEC-334), so it is dropped after the key check: an undeclared key with null is still C-OPT-1.
     *
     * @return array<array-key, mixed>
     */
    private static function optionsOf(string $fn, \stdClass $req): array
    {
        if (!\property_exists($req, 'options') || $req->options === null) {
            return [];
        }
        $options = $req->options;
        if (!$options instanceof \stdClass) {
            throw BrasilInterfaceApiException::badArgument($fn, 'options', 'C-OPT-1', 'options must be an object');
        }
        $given = \get_object_vars($options);
        foreach (\array_keys($given) as $key) {
            if (!\in_array($key, Registry::options($fn), true)) {
                throw BrasilInterfaceApiException::badArgument($fn, (string) $key, 'C-OPT-1', "unknown option {$key}");
            }
        }

        return \array_filter($given, static fn(mixed $value): bool => $value !== null);
    }
}
