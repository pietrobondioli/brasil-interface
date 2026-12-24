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

            $params = Registry::params($fn);
            if (\count($args) > \count($params)) {
                $counts = \sprintf('%d arguments, got %d', \count($params), \count($args));

                return ['refused' => "{$fn} takes {$counts}"];
            }
            // A missing argument is null: it is not text, so the request is refused for it, not read past the end.
            $args = \array_pad(\array_values(\array_map(static fn(mixed $arg): mixed => self::whole($arg), $args)), \count($params), null);

            return ['returns' => self::send($fn, $args, self::optionsOf($fn, $req), [])];
        } catch (NotText $e) {
            return ['refused' => $e->getMessage()];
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

    /** A whole float (2.0, 1e20) as the integer, held at the ends of the int range (DEC-336). Other values stay. */
    private static function whole(mixed $value): mixed
    {
        if (!\is_float($value) || \floor($value) !== $value) {
            return $value;
        }

        return match (true) {
            $value >= 2.0 ** 63 => PHP_INT_MAX,
            $value <= -(2.0 ** 63) => PHP_INT_MIN,
            default => (int) $value,
        };
    }

    /**
     * The call. An argument that is not text goes as the empty text, which every function refuses, so an error of an option
     * or of another argument still comes first (C-SIG-12). When there is none, the request is refused with NotText.
     *
     * @param list<mixed> $args
     * @param array<array-key, mixed> $options
     * @param list<string> $unsent the names of the arguments that are not text
     */
    private static function send(string $fn, array $args, array $options, array $unsent): mixed
    {
        try {
            $value = Registry::call($fn, $args, $options);
        } catch (NotText $e) {
            $names = Registry::params($fn);
            $empty = static fn(mixed $arg, string $name): mixed => $name === $e->name ? '' : $arg;
            $args = \array_map($empty, $args, $names);

            return self::send($fn, $args, $options, [...$unsent, $e->name]);
        } catch (BrasilInterfaceApiException $e) {
            if ($unsent === [] || ($e->field !== null && !\in_array($e->field, $unsent, true))) {
                throw $e;
            }
            $value = null;
        }

        return $unsent === [] ? $value : throw new NotText($unsent[0]);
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
