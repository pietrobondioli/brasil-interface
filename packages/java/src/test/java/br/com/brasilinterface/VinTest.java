package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.function.BiFunction;
import java.util.function.Function;
import org.junit.jupiter.api.Test;

class VinTest {
  private static final Vin.IsValidOptions STRICT =
      Vin.IsValidOptions.builder().mode(Mode.STRICT).build();

  @Test
  void permissiveChecksShapeAndModelYearOnly() {
    assertTrue(Vin.isValid("5GZCZ43D13S812715"));
    assertTrue(Vin.isValid("1m8gdm9axkp042788"));
    assertTrue(Vin.isValid("SGZCZ43D13S812715"));
    assertFalse(Vin.isValid("1M8GDM9AXKP04278"));
    assertFalse(Vin.isValid("1M8GDM9AIKP042788"));
    assertFalse(Vin.isValid("1M8GDM9AXUP042788"));
    assertFalse(Vin.isValid("1M8GDM9AX0P042788"));
  }

  @Test
  void strictChecksTheNinthPosition() {
    assertTrue(Vin.isValid("1M8GDM9AXKP042788", STRICT));
    assertTrue(Vin.isValid("5GZCZ43D13S812715", STRICT));
    assertFalse(Vin.isValid("SGZCZ43D13S812715", STRICT));
    assertFalse(Vin.isValid("1M8GDM9A0KP042788", STRICT));
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    BiFunction<String, Vin.IsValidOptions, Boolean> isValid = Vin::isValid;
    assertTrue(isValid.apply("1M8GDM9A0KP042788", null));
    Function<Mode, Vin.IsValidOptions.Builder> mode = Vin.IsValidOptions.builder()::mode;
    assertTrue(Vin.isValid("1M8GDM9A0KP042788", mode.apply(null).build()));
  }

  @Test
  void badInputIsFalseAndNeverThrows() {
    BiFunction<String, Vin.IsValidOptions, Boolean> isValid = Vin::isValid;
    assertFalse(isValid.apply(null, STRICT));
    assertFalse(isValid.apply("", STRICT));
    assertFalse(Vin.isValid("1M8GDM9AXKP0427889"));
    assertFalse(Vin.isValid("1M8GDM9AXKP042788\u00a0x"));
  }

  @Test
  void modelYearLetterIsTheFirstYearCode() {
    assertTrue(Vin.isValid("1M8GDM9AXAP042788"));
  }
}
