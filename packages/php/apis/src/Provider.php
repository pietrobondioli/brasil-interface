<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/**
 * The provider of Cep::getAddressInfo (cep.R16, DEC-102): `viaCep` or `brasilApi`. Any other name is refused before a
 * request. This is a class and not an enum: an enum's from() throws ValueError, not invalid_argument.
 */
final readonly class Provider
{
    /** Any name but `viaCep` or `brasilApi` is invalid_argument naming `provider` (cep.R16). */
    public function __construct(public string $name)
    {
        if ($name !== 'viaCep' && $name !== 'brasilApi') {
            throw BrasilInterfaceApiException::badArgument('cep.getAddressInfo', 'provider', 'cep.R16', 'provider is not viaCep or brasilApi');
        }
    }

    /** The provider called `$name`; the generated registry reads the option this way. */
    public static function from(string $name): self
    {
        return new self($name);
    }
}
