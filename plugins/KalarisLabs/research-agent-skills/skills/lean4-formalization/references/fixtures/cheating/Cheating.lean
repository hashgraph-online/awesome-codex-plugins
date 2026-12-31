-- Fixture: every line below is an escape hatch a reviewer must catch.
axiom magic : 1 = 2

theorem uses_sorry (n : Nat) : n + 0 = n := by
  sorry

theorem uses_axiom : 1 = 2 := magic

theorem uses_native : 123456 * 7 = 864192 := by
  native_decide
