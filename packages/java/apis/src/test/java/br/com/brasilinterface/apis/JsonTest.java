package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotSame;
import static org.junit.jupiter.api.Assertions.assertSame;

import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

/**
 * The reader of the replies: every value kind, every escape, and each text that is not one JSON
 * value.
 */
class JsonTest {
  @Test
  void keepingNumbersReadsEachNumberAsItsTextAndEveryOtherValueAsBefore() {
    assertEquals(
        List.of(new Json.NumberText("-1.5e+3"), true, "a\"-1", new Json.NumberText("0")),
        Json.parseKeepingNumbers("[-1.5e+3,true,\"a\\\"-1\",0]"));
    assertEquals(new Json.NumberText("1E-3"), Json.parseKeepingNumbers("1E-3"));
  }

  @Test
  void stringIsNeverNumberEvenWhenItLooksLikeOne() {
    assertEquals("13.75", Json.parseKeepingNumbers("\"13.75\""));
    assertEquals(Map.of("\u0001", "13.75"), Json.parseKeepingNumbers("{\"\\u0001\":\"13.75\"}"));
  }

  @Test
  void malformedNumberIsNoneEvenInFieldNobodyReads() {
    String[] bad = {
      "{\"nome\":\"a\",\"extra\":01}", "{\"nome\":\"a\",\"extra\":-}", "[1.,2]", "[+1]", "[.5]"
    };
    for (String text : bad) {
      assertSame(Json.NONE, Json.parseOrNone(text), text);
      assertSame(Json.NONE, Json.parseKeepingNumbers(text), text);
    }
  }

  @Test
  void readsEveryValueKind() {
    Object value =
        Json.parseOrNone(" {\"a\": [1, -1.5e3, 0.25, true, false, {}, []], \"b\": \"x\"} ");
    Map<?, ?> map = (Map<?, ?>) value;
    assertEquals(List.of(1.0, -1500.0, 0.25, true, false, Map.of(), List.of()), map.get("a"));
    assertEquals("x", map.get("b"));
  }

  @Test
  void readsEveryEscape() {
    assertEquals("\"\\/\b\f\n\r\té", Json.parseOrNone("\"\\\"\\\\\\/\\b\\f\\n\\r\\t\\u00e9\""));
  }

  @Test
  void whitespaceAroundEveryTokenOfAnObjectOrArrayIsSkipped() {
    assertEquals(Map.of(), Json.parseOrNone("{ }"));
    assertEquals(Map.of("a", 1.0), Json.parseOrNone("{\"a\" : 1 }"));
    assertEquals(List.of(), Json.parseOrNone("[ ]"));
    assertEquals(List.of(1.0), Json.parseOrNone("[1 ]"));
  }

  @Test
  void replyNestedOver100LevelsIsNone() {
    assertNotSame(Json.NONE, Json.parseOrNone("[".repeat(100) + "]".repeat(100)));
    assertSame(Json.NONE, Json.parseOrNone("[".repeat(101) + "]".repeat(101)));
    assertSame(Json.NONE, Json.parseOrNone("[".repeat(200_000)));
  }

  @Test
  void jsonNullOrAnythingElseIsNone() {
    String[] none = {
      "",
      "   ",
      "null",
      "{",
      "[1,]",
      "[1 2]",
      "{\"a\" 1}",
      "{\"a\":1,}",
      "{1:2}",
      "\"abc",
      "\"\u0001\"",
      "\"\\x\"",
      "\"\\u12\"",
      "tru",
      "tx",
      "nul",
      "01",
      "-",
      "x",
      "1 2",
      "[",
      "{\"a\":1",
      "{\"a\"}"
    };
    for (String text : none) {
      assertSame(Json.NONE, Json.parseOrNone(text), text);
      assertSame(Json.NONE, Json.parseKeepingNumbers(text), text);
    }
  }
}
