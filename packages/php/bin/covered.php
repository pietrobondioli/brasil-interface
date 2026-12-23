<?php

// Runs the covered tests (all but skip-coverage) as four PHPUnit processes at once, then merges their
// path coverage into build/clover.xml, the file bin/check-coverage.php reads. A shard owns whole units:
// a test class, or a spec family of a conformance class. The units are dealt out by size.

declare(strict_types=1);

use SebastianBergmann\CodeCoverage\CodeCoverage;
use SebastianBergmann\CodeCoverage\Report\Clover;

require __DIR__ . '/../vendor/autoload.php';

const SHARDS = 4;

/** The regular expression of the unit a test belongs to. */
function unit(string $name): string
{
    if (preg_match('/^.*ConformanceTest::testCase with data set "[^ ]+ /', $name, $family) === 1) {
        return '^' . preg_quote($family[0], '~');
    }
    if (str_contains($name, 'ConformanceTest::')) {
        return '^' . preg_quote($name, '~') . '$';
    }

    return '^' . preg_quote(explode('::', $name, 2)[0] . '::', '~');
}

/**
 * The conditional total of each source file in a clover report. Every shard loads every file, so a
 * merged total that differs from a shard's total means the merge added branches that do not match.
 *
 * @return array<string, int>
 */
function conditionals(string $report): array
{
    $xml = simplexml_load_file($report);
    if ($xml === false) {
        fwrite(STDERR, "covered: cannot read {$report}\n");
        exit(1);
    }

    $totals = [];
    $files = $xml->xpath('//file');
    foreach (is_array($files) ? $files : [] as $file) {
        $totals[(string) $file['name']] = (int) $file->metrics['conditionals'];
    }

    return $totals;
}

/** The coverage one shard wrote: a file that returns a CodeCoverage. */
function load(string $file): CodeCoverage
{
    $coverage = require $file;
    if (!$coverage instanceof CodeCoverage) {
        fwrite(STDERR, "covered: {$file} holds no coverage\n");
        exit(1);
    }

    return $coverage;
}

$root = dirname(__DIR__);
$cov = $root . '/build/cov';
$phpunit = PHP_BINARY . ' -d auto_prepend_file=' . escapeshellarg($root . '/bin/load-src.php')
    . ' ' . escapeshellarg($root . '/vendor/bin/phpunit');
$run = 'cd ' . escapeshellarg($root) . ' && XDEBUG_MODE=coverage ' . $phpunit;

exec($run . ' --list-tests --exclude-group skip-coverage 2>&1', $listed, $code);
if ($code !== 0) {
    fwrite(STDERR, "covered: cannot list the tests\n");
    exit(1);
}

$names = [];
foreach ($listed as $line) {
    if (str_starts_with($line, ' - ')) {
        // A data set is listed as testCase"label" or testCase#4; the filter matches it as "with data set".
        $names[] = (string) preg_replace('/^([^"#]+)(?=["#])/', '$1 with data set ', substr($line, 3));
    }
}

$sizes = array_count_values(array_map(unit(...), $names));
arsort($sizes);
$load = array_fill(0, SHARDS, 0);
$units = array_fill(0, SHARDS, []);
foreach ($sizes as $unit => $tests) {
    $least = array_keys($load, min($load), true)[0];
    $units[$least][] = $unit;
    $load[$least] += $tests;
}

if (!is_dir($cov)) {
    mkdir($cov, 0777, true);
}

$procs = [];
foreach ($units as $i => $alternatives) {
    $filter = escapeshellarg('~(?:' . implode('|', $alternatives) . ')~');
    $command = $run . ' --exclude-group skip-coverage --filter ' . $filter
        . ' --coverage-php ' . escapeshellarg("{$cov}/{$i}.cov")
        . ' > ' . escapeshellarg("{$cov}/{$i}.log") . ' 2>&1';
    $procs[$i] = proc_open($command, [], $pipes);
}

$failed = false;
foreach ($procs as $i => $proc) {
    if ($proc === false || proc_close($proc) !== 0) {
        $failed = true;
        fwrite(STDERR, "covered: shard {$i} failed, see {$cov}/{$i}.log\n");
    }
}
if ($failed) {
    exit(1);
}

for ($i = 0; $i < SHARDS; $i++) {
    (new Clover())->process(load("{$cov}/{$i}.cov"), "{$cov}/{$i}.xml");
}
$merged = load("{$cov}/0.cov");
for ($i = 1; $i < SHARDS; $i++) {
    $merged->merge(load("{$cov}/{$i}.cov"));
}
(new Clover())->process($merged, $root . '/build/clover.xml');

$total = conditionals($root . '/build/clover.xml');
for ($i = 0; $i < SHARDS; $i++) {
    foreach (conditionals("{$cov}/{$i}.xml") as $file => $count) {
        if (($total[$file] ?? null) !== $count) {
            fwrite(STDERR, "covered: merged conditionals of {$file} are " . ($total[$file] ?? 'missing') . ", shard {$i} has {$count}\n");
            exit(1);
        }
    }
}

printf("covered: %d tests in %d shards merged into build/clover.xml\n", count($names), SHARDS);
