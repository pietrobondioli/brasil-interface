<?php

// Eval program for conformance (tools/conformance/PROTOCOL.md): one JSON request per stdin line,
// one JSON response per stdout line. Only BrasilInterfaceException becomes `error`; anything else is `crash`.

declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Generated\Registry;

// A PHP warning or notice would print to stdout and corrupt the protocol: make it a crash instead.
set_error_handler(static function (int $severity, string $message, string $file, int $line): never {
    throw new ErrorException($message, 0, $severity, $file, $line);
});

/** @return array<string, mixed> */
function respond(string $line): array
{
    try {
        $req = json_decode($line, true, 512, JSON_THROW_ON_ERROR);
        $fn = is_array($req) ? ($req['fn'] ?? null) : null;
        $args = is_array($req) ? ($req['args'] ?? []) : [];
        $options = is_array($req) ? ($req['options'] ?? []) : [];
        if (!is_string($fn) || !is_array($args) || !is_array($options)) {
            throw new LogicException('malformed request');
        }

        return ['returns' => Registry::call($fn, $args, $options)];
    } catch (BrasilInterfaceException $e) {
        return ['error' => ['kind' => $e->kind->value, 'function' => $e->function]];
    } catch (Throwable $e) {
        return ['crash' => $e::class . ': ' . $e->getMessage()];
    }
}

while (($line = fgets(STDIN)) !== false) {
    if (trim($line) === '') {
        continue;
    }
    echo json_encode(respond($line), JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES), "\n";
}
