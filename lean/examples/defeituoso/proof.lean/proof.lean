/-- Variante defeituosa: o mesmo teorema "provado" a partir de um axioma
    escondido declarado no próprio ficheiro. O núcleo aceita a compilação,
    mas o axioma `cheat` não está na lista permitida do certificado. -/
axiom cheat (a b : Nat) : a + b = b + a

theorem add_comm_example (a b : Nat) : a + b = b + a := cheat a b
