namespace BrasilInterface.Tests;

/// <summary>Random sources for the generators' redraw loops: each call returns the next scripted value.</summary>
internal static class TestRandom
{
    internal static Func<int, int> Script(params int[] values)
    {
        Queue<int> queue = new(values);
        return _ => queue.Dequeue();
    }
}
