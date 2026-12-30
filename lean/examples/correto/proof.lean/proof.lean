/-- Exemplo autónomo do ReVerify (sem Mathlib): comutatividade da adição
    de naturais, provada com um lema da biblioteca padrão do Lean. -/
theorem add_comm_example (a b : Nat) : a + b = b + a := Nat.add_comm a b
