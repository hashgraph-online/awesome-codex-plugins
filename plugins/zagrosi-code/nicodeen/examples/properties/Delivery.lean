inductive Action where
  | send
  | fail

inductive Outcome where
  | delivered
  | retry
  | duplicate

def deliver : Bool → Action → Bool × Outcome
  | true, _ => (true, .duplicate)
  | false, .fail => (false, .retry)
  | false, .send => (true, .delivered)

def deliveries (sent : Bool) : List Action → Nat
  | [] => 0
  | action :: rest =>
    let (next, outcome) := deliver sent action
    match outcome with
    | .delivered => 1 + deliveries next rest
    | .retry => deliveries next rest
    | .duplicate => deliveries next rest

theorem no_more_deliveries (history : List Action) : deliveries true history = 0 := by
  induction history with
  | nil => rfl
  | cons _ _ ih => exact ih

theorem single_delivery (history : List Action) : deliveries false history ≤ 1 := by
  induction history with
  | nil => exact Nat.zero_le 1
  | cons action rest ih =>
    cases action with
    | fail => exact ih
    | send =>
      change 1 + deliveries true rest ≤ 1
      rw [no_more_deliveries]
      exact Nat.le_refl 1

#eval IO.println ("Lean " ++ Lean.versionString)
#print axioms single_delivery
