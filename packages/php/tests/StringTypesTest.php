<?php

declare(strict_types=1);

use BrasilInterface\Boleto;
use BrasilInterface\Cpf;
use BrasilInterface\Currency;
use BrasilInterface\Date;
use BrasilInterface\Ie;
use BrasilInterface\Municipality;
use BrasilInterface\PixCode;
use BrasilInterface\Pis;
use BrasilInterface\Renavam;
use BrasilInterface\VoterId;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/**
 * A text argument is a `string` parameter, so PHP raises \TypeError for any other type before the function runs
 * (C-NORM-1, C-OPT-2). The calls go through call_user_func_array: PHPStan would reject a literal non-string here.
 */
final class StringTypesTest extends TestCase
{
    /** @return iterable<string, array{callable, list<mixed>}> */
    public static function calls(): iterable
    {
        yield 'cpf.isValid' => [[Cpf::class, 'isValid'], [42]];
        yield 'cpf.format' => [[Cpf::class, 'format'], [42]];
        yield 'cpf.getInfo' => [[Cpf::class, 'getInfo'], [42]];
        yield 'pis.parse' => [[Pis::class, 'parse'], [42]];
        yield 'renavam.isValid' => [[Renavam::class, 'isValid'], [42]];
        yield 'voterId.isValid' => [[VoterId::class, 'isValid'], [42]];
        yield 'boleto.isValid' => [[Boleto::class, 'isValid'], [42]];
        yield 'currency.format' => [[Currency::class, 'format'], [null]];
        yield 'date.isHoliday' => [[Date::class, 'isHoliday'], [42]];
        yield 'ie.isValid' => [[Ie::class, 'isValid'], [42, 'SP']];
        yield 'ie.uf' => [[Ie::class, 'isValid'], ['110042490114', 42]];
        yield 'municipality.getByCode' => [[Municipality::class, 'getByCode'], [[]]];
        yield 'municipality.getCodeByName' => [[Municipality::class, 'getCodeByName'], [42, 'PA']];
        yield 'pixCode.isValid' => [[PixCode::class, 'isValid'], [42]];
    }

    /** @param list<mixed> $args */
    #[DataProvider('calls')]
    public function testAnotherTypeIsATypeError(callable $call, array $args): void
    {
        $this->expectException(\TypeError::class);
        \call_user_func_array($call, $args);
    }

    public function testTheRegistryRefusesAnotherTypeBeforeTheCall(): void
    {
        $this->expectException(\TypeError::class);
        \BrasilInterface\Generated\Registry::call('voterId.getInfo', [42], []);
    }
}
