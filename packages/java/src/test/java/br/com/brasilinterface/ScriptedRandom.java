package br.com.brasilinterface;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.Random;

/** A random source that returns the given values in order, then a fixed seeded sequence. */
final class ScriptedRandom extends Random {
  private static final long serialVersionUID = 1L;

  private final transient Deque<Integer> script = new ArrayDeque<>();
  private final transient Random rest = new Random(7);

  ScriptedRandom(int... values) {
    for (int v : values) {
      script.add(v);
    }
  }

  @Override
  public int nextInt(int bound) {
    Integer next = script.poll();
    return next == null ? rest.nextInt(bound) : next;
  }
}
