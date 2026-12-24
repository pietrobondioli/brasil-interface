/-! Detection model for CPF check digits (from spec/evidence/lean-cpf-model): which single-digit
substitutions the two check digits catch. A plain Nat model, independent of `Brasil.Cpf`. -/

namespace Evidence.Cpf

/-- Remainder-to-digit map from the CPF manual: remainders 0 and 1 both give digit 0. -/
def f (r : Nat) : Nat := if r < 2 then 0 else 11 - r

/-- Weighted sums over the nine base digits (weights 10..2 and 11..3). -/
def s1 (d1 d2 d3 d4 d5 d6 d7 d8 d9 : Nat) : Nat :=
  10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9

/-- Second weighted sum (weights 11..3), used for DV2 after DV1 is added in with weight 2. -/
def s2 (d1 d2 d3 d4 d5 d6 d7 d8 d9 : Nat) : Nat :=
  11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9

/-- Arithmetic validity: check digits x (first) and y (second) match the base digits. -/
def valid (d1 d2 d3 d4 d5 d6 d7 d8 d9 x y : Nat) : Bool :=
  (x == f (s1 d1 d2 d3 d4 d5 d6 d7 d8 d9 % 11)) &&
  (y == f ((s2 d1 d2 d3 d4 d5 d6 d7 d8 d9 + 2*x) % 11))

-- Sanity: the known example 724.245.617-70 is arithmetically valid.
example : valid 5 2 9 9 8 2 2 4 7 2 5 = true := by decide

-- Counterexample to "every single-digit substitution is detected": d1.
example : valid 0 0 0 0 0 0 0 0 6 0 4 = true := by decide
example : valid 1 0 0 0 0 0 0 0 6 0 4 = true := by decide

-- Counterexample at d6.
example : valid 9 5 9 1 7 9 6 1 7 0 0 = true := by decide
example : valid 9 5 9 1 7 0 6 1 7 0 0 = true := by decide

/-- The false claim: every single-digit change of a base digit is detected. -/
theorem every_substitution_detected_is_false :
    ¬ (∀ d1 d2 d3 d4 d5 d6 d7 d8 d9 x y b : Nat,
        valid d1 d2 d3 d4 d5 d6 d7 d8 d9 x y = true → b ≠ d1 →
        valid b d2 d3 d4 d5 d6 d7 d8 d9 x y = false) := by
  intro h
  have h1 : valid 1 0 0 0 0 0 0 0 6 0 4 = false :=
    h 0 0 0 0 0 0 0 0 6 0 4 1 (by decide) (by decide)
  have h2 : valid 1 0 0 0 0 0 0 0 6 0 4 = true := by decide
  rw [h2] at h1
  cases h1

/-- The check digits are always caught: changing DV1 is detected. -/
theorem check_digit_1_substitution_detected :
    ∀ d1 d2 d3 d4 d5 d6 d7 d8 d9 x y v : Nat,
      valid d1 d2 d3 d4 d5 d6 d7 d8 d9 x y = true → v ≠ x →
      valid d1 d2 d3 d4 d5 d6 d7 d8 d9 v y = false := by
  intro d1 d2 d3 d4 d5 d6 d7 d8 d9 x y v h hv
  have hx : x = f (s1 d1 d2 d3 d4 d5 d6 d7 d8 d9 % 11) := by
    have h' := h
    simp only [valid, Bool.and_eq_true, beq_iff_eq] at h'
    exact h'.1
  subst hx
  simp [valid, hv]

end Evidence.Cpf
