namespace BrasilInterface;

/// <summary>ICMS CST: an origin digit from Table A (0 to 8) and a Table B code in force (cst.R1 to R5).</summary>
public static class Cst
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [3], "cst.R5");

    /// <summary>The Table B codes in force, without the origin digit (cst.R4).</summary>
    private static readonly string[] TableB = ["00", "02", "10", "15", "20", "30", "40", "41", "50", "51", "53", "60", "61", "70", "90"];

    /// <summary>True when the value is an origin from 0 to 8 followed by a Table B code in force (cst.R5). Never throws because of the value.</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && s[0] is not '9' && Array.IndexOf(TableB, s[1..]) >= 0;
}
