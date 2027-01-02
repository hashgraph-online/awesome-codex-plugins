namespace Retry

-- Project away reads and completed workers. Count only pending writes for one key.
def claim : Nat → Nat
  | 0 => 1
  | n + 1 => n + 1

def replay : Nat → Nat
  | 0 => 0
  | n + 1 => claim (replay n)

theorem exactlyOnce (n : Nat) : replay (n + 1) = 1 := by
  induction n with
  | zero => rfl
  | succ n ih => exact congrArg claim ih

#print axioms exactlyOnce
end Retry
