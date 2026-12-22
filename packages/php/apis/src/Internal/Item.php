<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

/**
 * One value of a reply, read field by field. A field that is missing or has the wrong type is upstream (C-ERR-2).
 * `fn` is the spec id the upstream error carries.
 */
final readonly class Item
{
    /** A JSON number in short decimal form, with no exponent (brasilApi.R18). */
    private const DECIMAL = '/\A-?[0-9]+(?:\.[0-9]+)?\z/';

    public function __construct(
        public string $fn,
        private mixed $value,
    ) {}

    /** The value of one field, as an item of its own. */
    public function item(string $name): self
    {
        return new self($this->fn, $this->field($name));
    }

    /**
     * One result per element of a list reply, each read by `$read`. A value that is not a list is upstream.
     *
     * @template T
     * @param \Closure(self): T $read
     * @return list<T>
     */
    public function map(\Closure $read): array
    {
        if (!\is_array($this->value)) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }
        $results = [];
        foreach ($this->value as $raw) {
            $results[] = $read(new self($this->fn, $raw));
        }

        return $results;
    }

    public function text(string $name): string
    {
        return $this->textOf($this->field($name));
    }

    /** A text, or null when the reply sends null. */
    public function optText(string $name): ?string
    {
        $value = $this->field($name);

        return $value === null ? null : $this->textOf($value);
    }

    /** @return list<string> */
    public function texts(string $name): array
    {
        $values = $this->field($name);
        if (!\is_array($values)) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }

        return \array_values(\array_map($this->textOf(...), $values));
    }

    /** A whole number, or null when the reply sends null. */
    public function optInt(string $name): ?int
    {
        $value = $this->field($name);
        if ($value !== null && !\is_int($value)) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }

        return $value;
    }

    /** A JSON number in its short decimal form, with no exponent: `13.75`. Anything else is upstream (brasilApi.R18). */
    public function decimal(string $name): string
    {
        $value = $this->field($name);
        $text = (\is_int($value) || \is_float($value)) ? (string) \json_encode($value) : '';
        if (\preg_match(self::DECIMAL, $text) !== 1) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }

        return $text;
    }

    /** One field of an object. A value that is not an object is upstream. */
    private function field(string $name): mixed
    {
        if (!$this->value instanceof \stdClass) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }

        return $this->value->{$name} ?? null;
    }

    private function textOf(mixed $value): string
    {
        if (!\is_string($value)) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }

        return $value;
    }
}
