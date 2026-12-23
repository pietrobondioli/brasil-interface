package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

class IeTest {
  private static final Pattern PLAIN = Pattern.compile("[0-9]{12}");
  private static final Pattern MASKED =
      Pattern.compile("[0-9]{3}\\.[0-9]{3}\\.[0-9]{3}\\.[0-9]{3}");
  private static final List<String> UFS_ON_HOLD =
      List.of(
          "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB",
          "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SE", "TO");

  @Test
  void generatesValidStateRegistrationsInBothFormsForEveryDraw() {
    Ie.GenerateOptions plain = Ie.GenerateOptions.builder().uf("SP").build();
    Ie.GenerateOptions formatted = Ie.GenerateOptions.builder().uf("SP").formatted(true).build();
    for (int i = 0; i < 2000; i++) {
      String v = Ie.generate(plain);
      assertTrue(PLAIN.matcher(v).matches(), v);
      assertTrue(Ie.isValid(v, "SP"), v);
      String masked = Ie.generate(formatted);
      assertTrue(MASKED.matcher(masked).matches(), masked);
      assertTrue(Ie.isValid(masked, "SP"), masked);
    }
  }

  @Test
  void generatesSpWhenNoOptionUfIsGiven() {
    for (int i = 0; i < 200; i++) {
      String v = Ie.generate(Ie.GenerateOptions.builder().build());
      assertTrue(PLAIN.matcher(v).matches(), v);
      assertTrue(Ie.isValid(v, "SP"), v);
    }
  }

  @Test
  void noArgumentAndNullOptionsMeanTheDefaults() {
    assertTrue(PLAIN.matcher(Ie.generate()).matches());
    assertTrue(PLAIN.matcher(Ie.generate((Ie.GenerateOptions) null)).matches());
  }

  @Test
  void variesAcrossDraws() {
    Ie.GenerateOptions sp = Ie.GenerateOptions.builder().uf("SP").build();
    Set<String> values = new HashSet<>();
    for (int i = 0; i < 2000; i++) {
      values.add(Ie.generate(sp));
    }
    assertTrue(values.size() > 1990, "distinct values: " + values.size());
  }

  @Test
  void acceptsTheUfTrimmedAndCaseFolded() {
    assertTrue(
        PLAIN.matcher(Ie.generate(Ie.GenerateOptions.builder().uf(" sp ").build())).matches());
  }

  @Test
  void raisesUnsupportedForEveryUfOnHold() {
    for (String uf : UFS_ON_HOLD) {
      BrasilInterfaceException e =
          assertThrows(
              BrasilInterfaceException.class,
              () -> Ie.generate(Ie.GenerateOptions.builder().uf(uf).build()));
      assertEquals(ErrorKind.UNSUPPORTED, e.getKind(), uf);
      assertEquals("ie.R1", e.getRule(), uf);
    }
  }

  @Test
  void raisesInvalidArgumentNamingUfForCodeOutsideTheTwentySeven() {
    BrasilInterfaceException e =
        assertThrows(
            BrasilInterfaceException.class,
            () -> Ie.generate(Ie.GenerateOptions.builder().uf("XX").build()));
    assertEquals(ErrorKind.INVALID_ARGUMENT, e.getKind());
    assertEquals("ie.generate", e.getFunction());
    assertEquals("uf", e.getField().orElseThrow());
  }
}
