<?php

declare(strict_types=1);

namespace BrasilInterface\Internal;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Generated\Registry;
use Throwable;

/** One eval request line (tools/conformance/PROTOCOL.md) to its response. Only BrasilInterfaceException is `error`. */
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
            if (!\is_string($fn) || !\is_array($args) || !\is_array($options)) {
                throw new \LogicException('malformed request');
            }

            return ['returns' => Registry::call($fn, $args, $options)];
        } catch (BrasilInterfaceException $e) {
            return ['error' => ['kind' => $e->kind->value, 'function' => $e->function]];
        } catch (Throwable $e) {
            return ['crash' => $e::class . ': ' . $e->getMessage()];
        }
    }
}
