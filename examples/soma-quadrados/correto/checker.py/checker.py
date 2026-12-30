"""Verificações de propriedades independentes, escritas a partir da afirmação
("a soma dos quadrados de 1 a 10"), NÃO a partir da implementação.
Corre o programa como caixa negra e compara com a fórmula fechada."""
import subprocess
import sys

def formula(n):
    return n * (n + 1) * (2 * n + 1) // 6

out = subprocess.run([sys.executable, "program.py"],
                     capture_output=True, text=True)
if out.returncode != 0:
    print("programa falhou", file=sys.stderr); sys.exit(1)
valor = int(out.stdout.strip())
esperado = formula(10)
if valor != esperado:
    print(f"propriedade falhou: programa deu {valor}, fórmula dá {esperado}",
          file=sys.stderr); sys.exit(1)
if not (0 < valor < 10 * 10 * 10):
    print("propriedade falhou: valor fora de limites óbvios", file=sys.stderr)
    sys.exit(1)
print(f"propriedades OK: {valor} == fórmula(10) == {esperado}")
