<?php

// Eval program for conformance (tools/conformance/PROTOCOL.md): one JSON request per stdin line,
// one JSON response per stdout line. The handler is BrasilInterface\Apis\Internal\Respond::line.

declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

use BrasilInterface\Apis\Internal\Respond;

// A PHP warning or notice would print to stdout and corrupt the protocol: make it a crash instead.
set_error_handler(static function (int $severity, string $message, string $file, int $line): never {
    throw new ErrorException($message, 0, $severity, $file, $line);
});

while (($line = fgets(STDIN)) !== false) {
    if (trim($line) === '') {
        continue;
    }
    echo json_encode(Respond::line($line), JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES), "\n";
}
