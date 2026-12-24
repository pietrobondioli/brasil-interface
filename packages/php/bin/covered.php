<?php

// Runs the covered tests (all but skip-coverage) as four PHPUnit processes at once, then merges their
// path coverage into build/clover.xml, the file bin/check-coverage.php reads. A shard owns whole units:
// a test class, or a spec family of a conformance class. The units are dealt out by size.
//
// With a directory argument (relative to packages/php), the same covered tests run, and the merged coverage and
// JUnit times go where Infection reads them: DIR/coverage-xml/index.xml and DIR/junit.xml
// (infection --coverage=DIR --skip-initial-tests). Infection's initial run is the covered tests in one process;
// this is the same run in four. Skip-coverage tests are left out of both, so their mutants are judged by the covered tests.

declare(strict_types=1);

use SebastianBergmann\CodeCoverage\CodeCoverage;
use SebastianBergmann\CodeCoverage\Report\Clover;
use PHPUnit\Runner\Version;
use SebastianBergmann\CodeCoverage\Report\Xml\Facade;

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

/** How many tests a shard ran: its JUnit report has one testcase for each. */
function executed(string $report): int
{
    $xml = is_file($report) ? simplexml_load_file($report) : false;
    if ($xml === false) {
        fwrite(STDERR, "covered: cannot read {$report}\n");
        exit(1);
    }

    $cases = $xml->xpath('//testcase');

    return is_array($cases) ? count($cases) : 0;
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

/**
 * One JUnit report in the shape of a single PHPUnit run: one testsuite per class, with its test cases from every
 * shard and its time the sum of them. Infection looks a class up by its testsuite name, so a class must appear once.
 *
 * @param list<string> $shards
 * @param non-empty-string $target
 */
function junit(array $shards, string $target): void
{
    $out = new DOMDocument('1.0', 'UTF-8');
    $root = $out->appendChild($out->createElement('testsuites'));
    $suites = [];
    foreach ($shards as $shard) {
        $doc = new DOMDocument();
        if ($shard === '' || $doc->load($shard) === false) {
            fwrite(STDERR, "covered: cannot read {$shard}\n");
            exit(1);
        }
        foreach ($doc->getElementsByTagName('testcase') as $case) {
            $class = $case->getAttribute('class');
            if (!isset($suites[$class])) {
                $suite = $out->createElement('testsuite');
                $suite->setAttribute('name', $class);
                $suite->setAttribute('file', $case->getAttribute('file'));
                $suites[$class] = $root->appendChild($suite);
            }
            $suites[$class]->appendChild($out->importNode($case, true));
            $time = (float) $suites[$class]->getAttribute('time') + (float) $case->getAttribute('time');
            $suites[$class]->setAttribute('time', (string) $time);
        }
    }
    $out->save($target);
}

$root = dirname(__DIR__);
$infection = isset($argv[1]) ? $root . '/' . $argv[1] : null;
$cov = $root . '/build/cov';
$phpunit = PHP_BINARY . ' -d auto_prepend_file=' . escapeshellarg($root . '/bin/load-src.php')
    . ' ' . escapeshellarg($root . '/vendor/bin/phpunit');
$run = 'cd ' . escapeshellarg($root) . ' && XDEBUG_MODE=coverage ' . $phpunit;
$select = ' --exclude-group skip-coverage';

exec($run . ' --list-tests' . $select . ' 2>&1', $listed, $code);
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

if ($names === []) {
    fwrite(STDERR, "covered: no test is listed, so there is nothing to cover\n");
    exit(1);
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
    $junit = ' --log-junit ' . escapeshellarg("{$cov}/{$i}.junit.xml");
    $command = $run . $select . ' --filter ' . $filter . $junit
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

// Each shard ran its own tests, so their sum must be the tests listed: a listed test that no shard ran, or a
// shard that ran a test no list has, is a gap in the coverage, not a smaller number to print.
$ran = 0;
for ($i = 0; $i < SHARDS; $i++) {
    $ran += executed("{$cov}/{$i}.junit.xml");
}
if ($ran !== count($names)) {
    fwrite(STDERR, "covered: the shards ran {$ran} tests, but " . count($names) . " are listed\n");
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

if ($infection !== null) {
    if (!is_dir($infection . '/coverage-xml')) {
        mkdir($infection . '/coverage-xml', 0777, true);
    }
    (new Facade(Version::id()))->process($merged, $infection . '/coverage-xml');
    junit(array_map(static fn(int $i): string => "{$cov}/{$i}.junit.xml", range(0, SHARDS - 1)), $infection . '/junit.xml');
    printf("covered: %d tests in %d shards written to %s\n", count($names), SHARDS, $argv[1]);
    exit(0);
}

printf("covered: %d tests in %d shards merged into build/clover.xml\n", count($names), SHARDS);
