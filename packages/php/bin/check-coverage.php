<?php

// Coverage gate for src/. Reads build/clover.xml (written by phpunit.xml.dist), prints the project
// totals, lists every file with a gap, and exits 1 when a metric named on the command line has a gap.
// Metrics: lines (statements), conditionals (branch points). Usage: check-coverage.php [lines,conditionals]

declare(strict_types=1);

$enforced = explode(',', $argv[1] ?? 'lines,conditionals');
$path = __DIR__ . '/../build/clover.xml';
$xml = is_file($path) ? simplexml_load_file($path) : false;
if ($xml === false) {
    fwrite(STDERR, "check-coverage: no report at {$path}; run make test\n");
    exit(2);
}

/** @return array<string, array{int, int}> metric => [covered, total] */
function totals(SimpleXMLElement $metrics): array
{
    return [
        'lines' => [(int) $metrics['coveredstatements'], (int) $metrics['statements']],
        'conditionals' => [(int) $metrics['coveredconditionals'], (int) $metrics['conditionals']],
    ];
}

$failed = false;
$project = totals($xml->project->metrics);
foreach ($project as $metric => [$covered, $total]) {
    printf("%-12s %d / %d\n", ucfirst($metric), $covered, $total);
    // 0 of 0 is no coverage at all (an empty or misread report), so an enforced metric fails on it too.
    $failed = $failed || (in_array($metric, $enforced, true) && ($total === 0 || $covered !== $total));
}
$files = $xml->xpath('//file');
foreach (is_array($files) ? $files : [] as $file) {
    foreach (totals($file->metrics) as $metric => [$covered, $total]) {
        if ($covered !== $total) {
            printf("  gap %s %s %d / %d\n", (string) $file['name'], $metric, $covered, $total);
        }
    }
}

exit($failed ? 1 : 0);
