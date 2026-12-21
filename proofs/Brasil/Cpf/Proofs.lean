import Brasil.Cpf

namespace Brasil.Cpf

open Brasil Brasil.WeightedSum

/-- cpf.R11: a substitution at position 1 can leave both check digits valid. -/
theorem singleSubstitutionLimit :
    isValid "00000000604" = true ∧ isValid "10000000604" = true := by
  decide

/-- Every digit character is one of the ten ASCII digits. -/
theorem digitOfFin (c : Char) (h : isDigitChar c = true) :
    ∃ i : Fin 10, c = Char.ofNat (48 + i.val) := by
  have hb : 48 ≤ c.toNat ∧ c.toNat ≤ 57 := by simpa [isDigitChar] using h
  refine ⟨⟨c.toNat - 48, by omega⟩, ?_⟩
  show c = Char.ofNat (48 + (c.toNat - 48))
  rw [show 48 + (c.toNat - 48) = c.toNat by omega]
  exact (Char.ofNat_toNat c).symm

/-- cpf.R5: every 11-digit string of one repeated digit is invalid. -/
theorem allSameRejected (c : Char) (h : isDigitChar c = true) :
    isValid (String.ofList (List.replicate 11 c)) = false := by
  have key : ∀ i : Fin 10,
      isValid (String.ofList (List.replicate 11 (Char.ofNat (48 + i.val)))) = false := by
    decide
  obtain ⟨i, rfl⟩ := digitOfFin c h
  exact key i

/-- cpf.R3, R4: for every 9-digit base the computed DV1 and DV2 are digits, because the
map covers remainders 10 and 11. The statement holds for any list, so the 9-digit case follows. -/
theorem checkDigitIsDigit (base : List Char) :
    isDigitChar (dv1 base) = true ∧ isDigitChar (dv2 base) = true := by
  have key : ∀ k, k < 11 →
      isDigitChar ((acceptedOf [(10, Accept.char '0'), (11, Accept.char '0')] (11 - k) .strict).headD '0') = true := by
    decide
  have g3 : ∀ l, isDigitChar (gen r3 l) = true := by
    intro l
    have := key (weightedSum r3 l % 11) (Nat.mod_lt _ (by decide))
    simpa [gen, accepted, entries, valueOf, r3] using this
  have g4 : ∀ l, isDigitChar (gen r4 l) = true := by
    intro l
    have := key (weightedSum r4 l % 11) (Nat.mod_lt _ (by decide))
    simpa [gen, accepted, entries, valueOf, r4] using this
  unfold dv1 dv2
  exact ⟨g3 _, g4 _⟩

/-- The ten digit characters are not white space and not a separator. -/
theorem digit_props : ∀ i : Fin 10,
    isWhiteSpace (Char.ofNat (48 + i.val)) = false ∧
      [' ', '.', '-'].contains (Char.ofNat (48 + i.val)) = false ∧
      (Char.ofNat (48 + i.val) ≠ ' ' ∧ Char.ofNat (48 + i.val) ≠ '.' ∧
        Char.ofNat (48 + i.val) ≠ '-') := by
  decide

/-- A digit character is not white space. -/
theorem ws_false (c : Char) (h : isDigitChar c = true) : isWhiteSpace c = false := by
  obtain ⟨i, rfl⟩ := digitOfFin c h
  exact (digit_props i).1

/-- A digit character is not one of the separators `' '`, `.`, `-`. -/
theorem not_sep (c : Char) (h : isDigitChar c = true) :
    c ≠ ' ' ∧ c ≠ '.' ∧ c ≠ '-' := by
  obtain ⟨i, rfl⟩ := digitOfFin c h
  exact (digit_props i).2.2

/-- If every position passes the digit test, every character is a digit. -/
theorem allPos_digits (i : Nat) (s : List Char)
    (h : allPos (fun _ c => isDigitChar c) i s = true) : ∀ c ∈ s, isDigitChar c = true := by
  induction s generalizing i with
  | nil => simp
  | cons x xs ih =>
    simp only [allPos, Bool.and_eq_true] at h
    intro c hc
    rcases List.mem_cons.mp hc with rfl | hc'
    · exact h.1
    · exact ih (i + 1) h.2 c hc'

/-- A masked 11-digit list canonicalises back to itself. -/
theorem canonical_mask (l : List Char) (hlen : l.length = 11)
    (hd : ∀ c ∈ l, isDigitChar c = true) :
    canonical (applyMask "ddd.ddd.ddd-dd".toList l) = some l := by
  match l, hlen with
  | [a, b, c, d, e, f, g, h, i, j, k], _ =>
    have ha := hd a (by simp)
    have hb := hd b (by simp)
    have hc := hd c (by simp)
    have hd' := hd d (by simp)
    have he := hd e (by simp)
    have hf := hd f (by simp)
    have hg := hd g (by simp)
    have hh := hd h (by simp)
    have hi := hd i (by simp)
    have hj := hd j (by simp)
    have hk := hd k (by simp)
    simp [canonical, Brasil.canonical, clean, trimChars, applyMask, ws_false, not_sep,
      allPos, ha, hb, hc, hd', he, hf, hg, hh, hi, hj, hk, cap]

/-- A canonical CPF has 11 characters, all digits. -/
theorem canonical_digits (cs l : List Char) (h : canonical cs = some l) :
    l.length = 11 ∧ ∀ c ∈ l, isDigitChar c = true := by
  unfold canonical Brasil.canonical at h
  dsimp only at h
  split at h
  · cases h
  · split at h
    · rename_i hc
      injection h with hsl
      subst hsl
      have h1 := (Bool.and_eq_true _ _).mp hc
      exact ⟨by simpa using h1.1, allPos_digits 1 _ h1.2⟩
    · cases h

/-- Formatting without obfuscation keeps validity: `isValid x = isValid s`. -/
theorem validIffValidFormatted (x s : String) (h : format x false = .ok s) :
    isValid x = isValid s := by
  unfold format at h
  split at h
  · cases h
  · rename_i l hx
    simp only [Bool.false_eq_true, ↓reduceIte, Except.ok.injEq] at h
    obtain ⟨hlen, hd⟩ := canonical_digits _ _ hx
    subst h
    have e1 : isValid x = validDigits l := by
      unfold isValid
      rw [hx]
    have e2 : isValid (maskChars "ddd.ddd.ddd-dd" l) = validDigits l := by
      unfold isValid maskChars
      rw [String.toList_ofList, canonical_mask l hlen hd]
    rw [e1, e2]

end Brasil.Cpf
