# Exemplo trabalhado — soma dos quadrados

Afirmação: **"A soma dos quadrados de 1 a 10 é 385."**

- `correto/program.py` — programa correto. `correto/checker.py` —
  verificações de propriedades independentes, escritas a partir da afirmação
  (fórmula fechada n(n+1)(2n+1)/6), não a partir da implementação.
- `defeituoso/program.py` — variante com defeito inserido de propósito:
  limite errado (off-by-one), soma só até 9 e produz 285.
- `cert-correto.json` — certificado criado a partir do programa correto.
- `relatorio-correto.md` — verificação do programa correto: **PASS em L2**
  (reprodução em ambiente limpo + propriedades independentes).
- `relatorio-defeituoso.md` — verificação da submissão defeituosa contra o
  certificado da afirmação: **FAIL em L0** (o hash do programa não coincide
  com o certificado; o defeito é apanhado antes sequer de correr).

Nota honesta, que faz parte do desenho: se alguém criar um certificado novo
a partir do programa defeituoso (registando 285 como resultado "esperado"),
a reprodução simples (L1) aprova-o — a verificação L1 prova que os ficheiros
reproduzem o resultado registado, não que o resultado está certo. É por
isso que existem as verificações de propriedades independentes (L2): com o
`checker.py` deste exemplo, um certificado criado a partir do defeituoso
falha, porque 285 ≠ fórmula(10). Este limite está declarado na
especificação (`../../SPEC.md`, secção 6) e em todos os relatórios, na
secção "Not verified".
