package br.com.brasilinterface.apis.conformance;

import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** Options of the wrong JSON type, which no builder can take. No call here sends a request. */
class AdapterTest {
  @Test
  void anOptionOfTheWrongTypeIsInvalidArgument() {
    for (String option : new String[] {"baseUrl", "timeout", "userAgent"}) {
      String reply =
          Eval.respond("{\"fn\":\"ibge.listStates\",\"options\":{\"" + option + "\":[]}}");
      assertTrue(reply.contains("\"kind\":\"invalid_argument\""), reply);
      assertTrue(reply.contains("\"field\":\"" + option + "\""), reply);
    }
  }
}
