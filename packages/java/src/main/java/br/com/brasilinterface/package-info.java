/**
 * Brazilian documents, municipalities, holidays, amounts in words, Pix codes and boletos, one class
 * per domain.
 *
 * <p>A value is a {@code String}. A {@code null} value is not a value (C-NORM-1): predicates return
 * {@code false}, and every other function throws {@link
 * br.com.brasilinterface.BrasilInterfaceException} with kind {@code INVALID_INPUT}. The {@code
 * generate} methods return test data only.
 */
@NullMarked
package br.com.brasilinterface;

import org.jspecify.annotations.NullMarked;
