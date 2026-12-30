"""Soma dos quadrados de 1 a 10 — VARIANTE COM DEFEITO INSERIDO DE PROPÓSITO.
Defeito: limite errado (off-by-one). range(1, 10) soma só até 9."""
def soma_quadrados(n):
    return sum(i * i for i in range(1, n))  # DEFEITO: devia ser n + 1

if __name__ == "__main__":
    print(soma_quadrados(10))
