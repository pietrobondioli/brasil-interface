<?php

// The peer of CurlTest: one answer per path, run by `php -S`. Nothing here leaves the machine.
declare(strict_types=1);

$uri = $_SERVER['REQUEST_URI'] ?? '/';
$path = parse_url(is_string($uri) ? $uri : '/', PHP_URL_PATH);
if ($path === '/redirect') {
    header('Location: /ok', true, 302);
} elseif ($path === '/limited') {
    header('Retry-After: 9', true, 429);
} elseif ($path === '/slow') {
    sleep(3);
} else {
    echo '[]';
}
