<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\ServiceItemData;
use BrasilInterface\Internal\Normalise;

/**
 * Service list subitem, `N.NN`: item 1 to 40 with no leading zero, a dot, two digits. `get()` reads the 200 subitems
 * with a wording; `isValid()` is true when `get()` finds one.
 */
final class ServiceItem
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A(?:[1-9]|[1-3][0-9]|40)\.[0-9]{2}\z/';

    /** @var array<array-key, string>|null the description of each subitem, built on first use */
    private static ?array $descriptions = null;

    /**
     * Whether the value is one of the 200 subitems with a wording (serviceItem.R2).
     */
    public static function isValid(string $value): bool
    {
        return self::get($value) !== null;
    }

    /** The record of a subitem, or null when there is none (C-NULL-1). Never raises for its key. */
    public static function get(string $value): ?ServiceItemInfo
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return null;
        }
        self::$descriptions ??= \array_column(ServiceItemData::SUBITEMS, 1, 0);

        return isset(self::$descriptions[$s]) ? new ServiceItemInfo($s, self::$descriptions[$s]) : null;
    }
}
