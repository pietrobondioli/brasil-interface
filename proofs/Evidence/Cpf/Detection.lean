import Evidence.Cpf

namespace Evidence.Cpf

-- Residue-level change: digit a -> b at a position with DV1 weight w1 and DV2 weight w2.
-- True iff both check digits still match, i.e. the substitution is undetected.
/-- Is the substitution of digit `a` by `b` at a position with DV1 weight `w1` and DV2 weight `w2` undetected? -/
def und (w1 w2 r1 r2 a b : Nat) : Bool :=
  (f ((r1 + w1*(b+11-a)) % 11) == f r1) &&
  (f ((r2 + w2*(b+11-a) + 2*f r1) % 11) == f ((r2 + 2*f r1) % 11))

-- Position d1 (weights 10 and 11): undetected substitutions exist.
theorem und_d1_has_counterexample :
    ¬ (∀ r1 < 11, ∀ r2 < 11, ∀ a < 10, ∀ b < 10, a ≠ b → und 10 11 r1 r2 a b = false) := by
  decide

-- Position d2 (weights 9 and 10): every substitution is detected.
theorem und_d2 : ∀ r1 < 11, ∀ r2 < 11, ∀ a < 10, ∀ b < 10, a ≠ b → und 9 10 r1 r2 a b = false := by
  decide

-- Position d3 (weights 8 and 9): every substitution is detected.
theorem und_d3 : ∀ r1 < 11, ∀ r2 < 11, ∀ a < 10, ∀ b < 10, a ≠ b → und 8 9 r1 r2 a b = false := by
  decide

-- Position d4 (weights 7 and 8): every substitution is detected.
theorem und_d4 : ∀ r1 < 11, ∀ r2 < 11, ∀ a < 10, ∀ b < 10, a ≠ b → und 7 8 r1 r2 a b = false := by
  decide

-- Position d5 (weights 6 and 7): every substitution is detected.
theorem und_d5 : ∀ r1 < 11, ∀ r2 < 11, ∀ a < 10, ∀ b < 10, a ≠ b → und 6 7 r1 r2 a b = false := by
  decide

-- Position d6 (weights 5 and 6): undetected substitutions exist.
theorem und_d6_has_counterexample :
    ¬ (∀ r1 < 11, ∀ r2 < 11, ∀ a < 10, ∀ b < 10, a ≠ b → und 5 6 r1 r2 a b = false) := by
  decide

-- Position d7 (weights 4 and 5): every substitution is detected.
theorem und_d7 : ∀ r1 < 11, ∀ r2 < 11, ∀ a < 10, ∀ b < 10, a ≠ b → und 4 5 r1 r2 a b = false := by
  decide

-- Position d8 (weights 3 and 4): every substitution is detected.
theorem und_d8 : ∀ r1 < 11, ∀ r2 < 11, ∀ a < 10, ∀ b < 10, a ≠ b → und 3 4 r1 r2 a b = false := by
  decide

-- Position d9 (weights 2 and 3): every substitution is detected.
theorem und_d9 : ∀ r1 < 11, ∀ r2 < 11, ∀ a < 10, ∀ b < 10, a ≠ b → und 2 3 r1 r2 a b = false := by
  decide


theorem pos2_detected (d1 d2 d3 d4 d5 d6 d7 d8 d9 x y b : Nat)
    (hdi : d2 < 10) (hb : b < 10) (hne : b ≠ d2)
    (h : valid d1 d2 d3 d4 d5 d6 d7 d8 d9 x y = true) :
    valid d1 b d3 d4 d5 d6 d7 d8 d9 x y = false := by
  have hk := und_d2 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) (by omega) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) (by omega) d2 hdi b hb (Ne.symm hne)
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at h
  obtain ⟨hx, hy⟩ := h
  rw [Bool.eq_false_iff]
  intro hc
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at hc
  obtain ⟨hx', hy'⟩ := hc
  subst hx
  have hu : und 9 10 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) d2 b = true := by
    unfold und
    have b1 : (10*d1 + 9*b + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 = ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 + 9*(b+11-d2)) % 11 := by omega
    have b2 : ((11*d1 + 10*b + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 10*(b+11-d2) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    have b3 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    rw [← b1, ← hx', ← b2, ← hy', ← b3, ← hy]
    simp
  rw [hu] at hk
  cases hk


theorem pos3_detected (d1 d2 d3 d4 d5 d6 d7 d8 d9 x y b : Nat)
    (hdi : d3 < 10) (hb : b < 10) (hne : b ≠ d3)
    (h : valid d1 d2 d3 d4 d5 d6 d7 d8 d9 x y = true) :
    valid d1 d2 b d4 d5 d6 d7 d8 d9 x y = false := by
  have hk := und_d3 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) (by omega) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) (by omega) d3 hdi b hb (Ne.symm hne)
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at h
  obtain ⟨hx, hy⟩ := h
  rw [Bool.eq_false_iff]
  intro hc
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at hc
  obtain ⟨hx', hy'⟩ := hc
  subst hx
  have hu : und 8 9 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) d3 b = true := by
    unfold und
    have b1 : (10*d1 + 9*d2 + 8*b + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 = ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 + 8*(b+11-d3)) % 11 := by omega
    have b2 : ((11*d1 + 10*d2 + 9*b + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 9*(b+11-d3) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    have b3 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    rw [← b1, ← hx', ← b2, ← hy', ← b3, ← hy]
    simp
  rw [hu] at hk
  cases hk


theorem pos4_detected (d1 d2 d3 d4 d5 d6 d7 d8 d9 x y b : Nat)
    (hdi : d4 < 10) (hb : b < 10) (hne : b ≠ d4)
    (h : valid d1 d2 d3 d4 d5 d6 d7 d8 d9 x y = true) :
    valid d1 d2 d3 b d5 d6 d7 d8 d9 x y = false := by
  have hk := und_d4 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) (by omega) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) (by omega) d4 hdi b hb (Ne.symm hne)
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at h
  obtain ⟨hx, hy⟩ := h
  rw [Bool.eq_false_iff]
  intro hc
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at hc
  obtain ⟨hx', hy'⟩ := hc
  subst hx
  have hu : und 7 8 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) d4 b = true := by
    unfold und
    have b1 : (10*d1 + 9*d2 + 8*d3 + 7*b + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 = ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 + 7*(b+11-d4)) % 11 := by omega
    have b2 : ((11*d1 + 10*d2 + 9*d3 + 8*b + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 8*(b+11-d4) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    have b3 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    rw [← b1, ← hx', ← b2, ← hy', ← b3, ← hy]
    simp
  rw [hu] at hk
  cases hk


theorem pos5_detected (d1 d2 d3 d4 d5 d6 d7 d8 d9 x y b : Nat)
    (hdi : d5 < 10) (hb : b < 10) (hne : b ≠ d5)
    (h : valid d1 d2 d3 d4 d5 d6 d7 d8 d9 x y = true) :
    valid d1 d2 d3 d4 b d6 d7 d8 d9 x y = false := by
  have hk := und_d5 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) (by omega) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) (by omega) d5 hdi b hb (Ne.symm hne)
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at h
  obtain ⟨hx, hy⟩ := h
  rw [Bool.eq_false_iff]
  intro hc
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at hc
  obtain ⟨hx', hy'⟩ := hc
  subst hx
  have hu : und 6 7 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) d5 b = true := by
    unfold und
    have b1 : (10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*b + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 = ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 + 6*(b+11-d5)) % 11 := by omega
    have b2 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*b + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 7*(b+11-d5) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    have b3 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    rw [← b1, ← hx', ← b2, ← hy', ← b3, ← hy]
    simp
  rw [hu] at hk
  cases hk


theorem pos7_detected (d1 d2 d3 d4 d5 d6 d7 d8 d9 x y b : Nat)
    (hdi : d7 < 10) (hb : b < 10) (hne : b ≠ d7)
    (h : valid d1 d2 d3 d4 d5 d6 d7 d8 d9 x y = true) :
    valid d1 d2 d3 d4 d5 d6 b d8 d9 x y = false := by
  have hk := und_d7 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) (by omega) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) (by omega) d7 hdi b hb (Ne.symm hne)
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at h
  obtain ⟨hx, hy⟩ := h
  rw [Bool.eq_false_iff]
  intro hc
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at hc
  obtain ⟨hx', hy'⟩ := hc
  subst hx
  have hu : und 4 5 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) d7 b = true := by
    unfold und
    have b1 : (10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*b + 3*d8 + 2*d9) % 11 = ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 + 4*(b+11-d7)) % 11 := by omega
    have b2 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*b + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 5*(b+11-d7) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    have b3 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    rw [← b1, ← hx', ← b2, ← hy', ← b3, ← hy]
    simp
  rw [hu] at hk
  cases hk


theorem pos8_detected (d1 d2 d3 d4 d5 d6 d7 d8 d9 x y b : Nat)
    (hdi : d8 < 10) (hb : b < 10) (hne : b ≠ d8)
    (h : valid d1 d2 d3 d4 d5 d6 d7 d8 d9 x y = true) :
    valid d1 d2 d3 d4 d5 d6 d7 b d9 x y = false := by
  have hk := und_d8 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) (by omega) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) (by omega) d8 hdi b hb (Ne.symm hne)
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at h
  obtain ⟨hx, hy⟩ := h
  rw [Bool.eq_false_iff]
  intro hc
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at hc
  obtain ⟨hx', hy'⟩ := hc
  subst hx
  have hu : und 3 4 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) d8 b = true := by
    unfold und
    have b1 : (10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*b + 2*d9) % 11 = ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 + 3*(b+11-d8)) % 11 := by omega
    have b2 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*b + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 4*(b+11-d8) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    have b3 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    rw [← b1, ← hx', ← b2, ← hy', ← b3, ← hy]
    simp
  rw [hu] at hk
  cases hk


theorem pos9_detected (d1 d2 d3 d4 d5 d6 d7 d8 d9 x y b : Nat)
    (hdi : d9 < 10) (hb : b < 10) (hne : b ≠ d9)
    (h : valid d1 d2 d3 d4 d5 d6 d7 d8 d9 x y = true) :
    valid d1 d2 d3 d4 d5 d6 d7 d8 b x y = false := by
  have hk := und_d9 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) (by omega) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) (by omega) d9 hdi b hb (Ne.symm hne)
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at h
  obtain ⟨hx, hy⟩ := h
  rw [Bool.eq_false_iff]
  intro hc
  simp only [valid, s1, s2, Bool.and_eq_true, beq_iff_eq] at hc
  obtain ⟨hx', hy'⟩ := hc
  subst hx
  have hu : und 2 3 ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11) ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) d9 b = true := by
    unfold und
    have b1 : (10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*b) % 11 = ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11 + 2*(b+11-d9)) % 11 := by omega
    have b2 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*b) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 3*(b+11-d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    have b3 : ((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 = (((11*d1 + 10*d2 + 9*d3 + 8*d4 + 7*d5 + 6*d6 + 5*d7 + 4*d8 + 3*d9) % 11) + 2 * f ((10*d1 + 9*d2 + 8*d3 + 7*d4 + 6*d5 + 5*d6 + 4*d7 + 3*d8 + 2*d9) % 11)) % 11 := by omega
    rw [← b1, ← hx', ← b2, ← hy', ← b3, ← hy]
    simp
  rw [hu] at hk
  cases hk


-- Check-digit substitutions are always detected (see Cpf.lean).
-- Concrete counterexamples at d1 and d6 (list level):
example : valid 0 0 0 0 0 0 0 0 6 0 4 = true ∧ valid 1 0 0 0 0 0 0 0 6 0 4 = true := by decide
example : valid 9 5 9 1 7 9 6 1 7 0 0 = true ∧ valid 9 5 9 1 7 0 6 1 7 0 0 = true := by decide

end Evidence.Cpf
