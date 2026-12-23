package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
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
    Ie.GenerateOptions formatted = Ie.GenerateOptions.builder().formatted(true).build();
    for (int i = 0; i < 2000; i++) {
      String plain = Ie.generate("SP", Ie.GenerateOptions.builder().build());
      assertTrue(PLAIN.matcher(plain).matches(), plain);
      assertTrue(Ie.isValid(plain, "SP"), plain);
      String masked = Ie.generate("SP", formatted);
      assertTrue(MASKED.matcher(masked).matches(), masked);
      assertTrue(Ie.isValid(masked, "SP"), masked);
    }
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    assertTrue(PLAIN.matcher(Ie.generate("SP")).matches());
    assertTrue(PLAIN.matcher(Ie.generate("SP", null)).matches());
  }

  @Test
  void acceptsTheUfTrimmedAndCaseFolded() {
    assertTrue(PLAIN.matcher(Ie.generate(" sp ", null)).matches());
  }

  @Test
  void raisesUnsupportedForEveryUfOnHold() {
    for (String uf : UFS_ON_HOLD) {
      BrasilInterfaceException e =
          assertThrows(BrasilInterfaceException.class, () -> Ie.generate(uf, null));
      assertEquals(ErrorKind.UNSUPPORTED, e.getKind(), uf);
      assertEquals("ie.R1", e.getRule(), uf);
    }
  }

  @Test
  void raisesInvalidArgumentNamingUfForCodeOutsideTheTwentySeven() {
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> Ie.generate("XX", null));
    assertEquals(ErrorKind.INVALID_ARGUMENT, e.getKind());
    assertEquals("ie.generate", e.getFunction());
    assertEquals("uf", e.getField().orElseThrow());
  }
}
