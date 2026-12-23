package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Optional;
import org.junit.jupiter.api.Test;

class ServiceItemTest {
  @Test
  void acceptsSubitemsWithSpacesInsideAndAtTheEnds() {
    assertTrue(ServiceItem.isValid("1.01"));
    assertTrue(ServiceItem.isValid("40.01"));
    assertTrue(ServiceItem.isValid("1.03"));
    assertTrue(ServiceItem.isValid(" 1.02 "));
    assertTrue(ServiceItem.isValid("1. 02"));
  }

  @Test
  void rejectsVetoedSubitemLeadingZeroItemOutOfRangeAndWrongShape() {
    assertFalse(ServiceItem.isValid("3.01"));
    assertFalse(ServiceItem.isValid("01.01"));
    assertFalse(ServiceItem.isValid("41.01"));
    assertFalse(ServiceItem.isValid("1.1"));
    assertFalse(ServiceItem.isValid("1.0100"));
    assertFalse(ServiceItem.isValid("1-01"));
    assertFalse(ServiceItem.isValid("1.0a"));
    assertFalse(ServiceItem.isValid("１.０１"));
    assertFalse(ServiceItem.isValid("1.01."));
  }

  @Test
  void givesFalseForNullOrOverCapWithoutThrowing() {
    assertFalse(ServiceItem.isValid(null));
    assertFalse(ServiceItem.isValid("1.01" + " ".repeat(253)));
  }

  @Test
  void returnsTheSubitemWithTheWordingInForce() {
    assertEquals(
        Optional.of(
            new ServiceItem.ServiceItemInfo("1.01", "Análise e desenvolvimento de sistemas.")),
        ServiceItem.get("1.01"));
    assertEquals("Programação.", ServiceItem.get(" 1.02 ").orElseThrow().description());
    assertTrue(
        ServiceItem.get("1.03")
            .orElseThrow()
            .description()
            .startsWith("Processamento, armazenamento ou hospedagem"));
  }

  @Test
  void givesNoneForVetoedSubitemWrongShapeAndNull() {
    assertEquals(Optional.empty(), ServiceItem.get("3.01"));
    assertEquals(Optional.empty(), ServiceItem.get("01.01"));
    assertEquals(Optional.empty(), ServiceItem.get("41.01"));
    assertEquals(Optional.empty(), ServiceItem.get(null));
  }
}
