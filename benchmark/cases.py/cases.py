"""Mini-banco de defeitos inicial do ReVerify (v0).

12 casos com defeito inserido de propósito + os 12 programas corretos
correspondentes como controlos limpos. Cada caso é um programa pequeno e
determinístico que imprime um único número. O resultado esperado é sempre o
do programa correto: um caso com defeito é "detetado" quando a verificação
ReVerify falha (a saída reproduzida difere da esperada); um controlo é um
"falso positivo" quando a verificação falha sobre o programa correto.

Classes de defeito (fixadas nesta versão, antes de qualquer afinação):
  sign_flip       sinal trocado
  off_by_one      limite errado por um
  swapped_vars    variáveis trocadas
  stale_output    imprime um valor desatualizado em vez do calculado
  wrong_operator  operador errado
"""

# Cada entrada: (id, classe, fonte_correta, fonte_com_defeito)
CASES = [
    ("sf1", "sign_flip",
     "print(10 - 4)\n",
     "print(4 - 10)  # DEFEITO: sinal trocado\n"),
    ("sf2", "sign_flip",
     "print(-3 * 5)\n",
     "print(3 * 5)  # DEFEITO: sinal trocado\n"),
    ("sf3", "sign_flip",
     "print(7 - (2 + 9))\n",
     "print(7 + (2 + 9))  # DEFEITO: sinal trocado\n"),
    ("ob1", "off_by_one",
     "print(sum(range(1, 11)))\n",
     "print(sum(range(1, 10)))  # DEFEITO: limite errado por um\n"),
    ("ob2", "off_by_one",
     "print(len([x for x in range(0, 21) if x % 2 == 0]))\n",
     "print(len([x for x in range(0, 20) if x % 2 == 0]))  # DEFEITO: exclui o 20\n"),
    ("ob3", "off_by_one",
     "import math\nprint(math.factorial(5))\n",
     "import math\nprint(math.factorial(4))  # DEFEITO: um a menos\n"),
    ("sv1", "swapped_vars",
     "a, b = 20, 4\nprint(a // b)\n",
     "a, b = 20, 4\nprint(b // a)  # DEFEITO: variáveis trocadas\n"),
    ("sv2", "swapped_vars",
     "a, b = 2, 7\nprint(3 * a + b)\n",
     "a, b = 2, 7\nprint(3 * b + a)  # DEFEITO: variáveis trocadas\n"),
    ("st1", "stale_output",
     "x = 5\nx = x * 3\nprint(x)\n",
     "x = 5\ncopia = x\nx = x * 3\nprint(copia)  # DEFEITO: imprime valor desatualizado\n"),
    ("st2", "stale_output",
     "total = 0\nfor v in [4, 5, 6]:\n    total += v\nprint(total)\n",
     "total = 0\nfor v in [4, 5, 6]:\n    total += v\n    registo = total\nprint(9)  # DEFEITO: imprime registo antigo fixo\n"),
    ("wo1", "wrong_operator",
     "print(6 * 7)\n",
     "print(6 + 7)  # DEFEITO: operador errado\n"),
    ("wo2", "wrong_operator",
     "print(2 ** 5)\n",
     "print(2 * 5)  # DEFEITO: operador errado\n"),
]
