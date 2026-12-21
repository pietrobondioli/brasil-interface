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
            $fn = \is_array($req) ? ($req['fn'] ?? null) : null;
            $args = \is_array($req) ? ($req['args'] ?? []) : [];
            $options = \is_array($req) ? ($req['options'] ?? []) : [];
            if (!\is_string($fn) || !\is_array($args)) {
                throw new \LogicException('malformed request');
            }
            if (!\is_array($options)) {
                throw BrasilInterfaceApiException::badArgument($fn, 'options', 'options must be an object');
            }

            return ['returns' => Registry::call($fn, $args, $options)];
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
}
