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
            $req = \json_decode($line, true, 512, JSON_THROW_ON_ERROR);
            // The same text as objects: an array here is a JSON list, which is not an options object (C-OPT-1).
            $object = \json_decode($line, false, 512, JSON_THROW_ON_ERROR);
            $fn = \is_array($req) ? ($req['fn'] ?? null) : null;
            $args = \is_array($req) ? ($req['args'] ?? []) : [];
            if (!$object instanceof \stdClass || !\is_string($fn) || !\is_array($args)) {
                throw new \LogicException('malformed request');
            }

            return ['returns' => Registry::call($fn, $args, self::optionsOf($fn, $object))];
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
     * The options of a request (C-OPT-1): an object whose keys the function declares. A missing `options` is {}. A
     * list, a string, a number or null is invalid_argument naming `options`; an undeclared key names itself.
     *
     * @return array<array-key, mixed>
     */
    private static function optionsOf(string $fn, \stdClass $object): array
    {
        if (!\property_exists($object, 'options')) {
            return [];
        }
        $options = $object->options;
        if (!$options instanceof \stdClass) {
            throw BrasilInterfaceApiException::badArgument($fn, 'options', 'options must be an object');
        }
        $given = \get_object_vars($options);
        foreach (\array_keys($given) as $key) {
            if (!\in_array($key, Registry::options($fn), true)) {
                throw BrasilInterfaceApiException::badArgument($fn, (string) $key, "unknown option {$key}");
            }
        }

        return $given;
    }
}
