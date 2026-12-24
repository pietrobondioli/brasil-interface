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
    /** The largest integer a JSON number can carry and still be exact (2^53 - 1). */
    private const MAX_SAFE = 9007199254740991;

    /** @param ?string $numberKey the key that marks a number as text in this reply (Http::getJson); null for none */
    public function __construct(
        public string $fn,
        private mixed $value,
        private ?string $numberKey = null,
    ) {}

    /** The value of one field, as an item of its own. */
    public function item(string $name): self
    {
        return new self($this->fn, $this->field($name), $this->numberKey);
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
            $results[] = $read(new self($this->fn, $raw, $this->numberKey));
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
        if ($value !== null && (!\is_int($value) || $value > self::MAX_SAFE || $value < -self::MAX_SAFE)) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }

        return $value;
    }

    /**
     * A JSON number in its short decimal form, with no exponent: `13.75`, and `13` for `13.0`. Anything else is
     * upstream (brasilApi.R18).
     */
    public function decimal(string $name): string
    {
        $text = $this->numberText($this->field($name));
        if ($text === null || \preg_match(self::DECIMAL, $text) !== 1) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }

        return \str_contains($text, '.') ? \rtrim(\rtrim($text, '0'), '.') : $text;
    }

    /**
     * The text of a number that keeps its text (Http::numbersAsText), or null for any other value. Only an object whose
     * one key is this reply's number key, with a string, is a number.
     */
    private function numberText(mixed $value): ?string
    {
        if (!$value instanceof \stdClass || $this->numberKey === null) {
            return null;
        }
        $fields = \get_object_vars($value);

        return \count($fields) === 1 && \is_string($fields[$this->numberKey] ?? null) ? $fields[$this->numberKey] : null;
    }

    /** One field of an object. A key the reply does not have, or a value that is not an object, is upstream (C-ERR-2). */
    private function field(string $name): mixed
    {
        if (!$this->value instanceof \stdClass || !\property_exists($this->value, $name)) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }

        return $this->value->{$name};
    }

    private function textOf(mixed $value): string
    {
        if (!\is_string($value)) {
            throw Http::upstream($this->fn, 'the reply has an unknown shape');
        }

        return $value;
    }
}
