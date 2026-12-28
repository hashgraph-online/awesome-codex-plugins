namespace Clean

/-- Addition of zero on the right is the identity. -/
theorem add_zero_right (n : Nat) : n + 0 = n := rfl

theorem add_comm_example (a b : Nat) : a + b = b + a := Nat.add_comm a b

end Clean
