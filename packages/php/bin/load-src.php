<?php

// auto_prepend_file of every covered shard. PHP compiles a file differently when a class it names is
// already declared (a class constant is folded into the opcodes), so the branch offsets of a file
// depend on what ran before it. Loading every src file in one fixed order makes each shard compile
// each file the same way, and so merged path coverage lines up.

declare(strict_types=1);

$root = dirname(__DIR__);
foreach (['src', 'apis/src'] as $dir) {
    $files = [];
    foreach (['*.php', '*/*.php', '*/*/*.php'] as $pattern) {
        $found = glob($root . '/' . $dir . '/' . $pattern);
        $files = array_merge($files, is_array($found) ? $found : []);
    }
    sort($files, SORT_STRING);
    foreach ($files as $file) {
        require_once $file;
    }
}
