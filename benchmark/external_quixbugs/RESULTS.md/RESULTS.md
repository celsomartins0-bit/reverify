# ReVerify — Fase 3: benchmark externo QuixBugs (30 dez 2026)

Primeira medição do ReVerify contra defeitos que **não são nossos**: o
conjunto público QuixBugs (github.com/jkoppel/QuixBugs), programas
clássicos com defeitos reais de uma linha, escritos por outras pessoas,
com casos de teste publicados pelos autores do conjunto.

## Método

- 31 programas têm casos de teste JSON utilizáveis; todos os 31 entraram
  (nenhum excluído).
- Cada função foi embrulhada numa CLI mínima (argumentos em JSON, resultado
  em JSON). Saídas esperadas calculadas correndo a versão correta pelo
  mesmo embrulho e conferidas contra as saídas publicadas no conjunto.
- Certificado ReVerify por programa: caso registado = 1.º caso de teste;
  propriedades declaradas = até 4 casos seguintes. Limite de 15 s por
  corrida (o padrão da ferramenta é 120 s; estes programas terminam em
  <1 s — o limite só corta ciclos infinitos).
- Deteção = a verificação da versão com defeito falhar. Falso positivo =
  a verificação da versão correta falhar.

## Resultado

- **Defeitos externos detetados: 30 de 31 (96,8%)** — 12 por reprodução
  direta do caso registado (L1) e 18 só pelas propriedades declaradas
  (L2). Ou seja: sem o mecanismo L2, 18 destes defeitos reais passavam.
- **Falsos positivos: 0 de 31** controlos (todas as versões corretas
  passaram).
- Tempo total da corrida: ~2 minutos.

## O único falhanço: `lis`

A versão com defeito de `lis` (maior subsequência crescente) produz
exatamente as mesmas saídas que a correta nos primeiros 5 casos de
teste; só diverge a partir do 9.º caso (verificado por nós à parte:
difere em 4 dos casos publicados, o primeiro deles o caso n.º 9). O
certificado só declarava os primeiros 5 casos, por isso não havia como
o apanhar. **É um limite de cobertura dos casos declarados, não uma
falha do verificador** — e indica a correção óbvia: declarar mais casos
por certificado apanha mais defeitos. Quem usa a ferramenta escolhe
quantos casos declara; a ferramenta verifica exatamente o que foi
declarado, nem mais nem menos.

## Leitura honesta

- Os defeitos são externos e reais, mas são defeitos "de manual" de uma
  linha em programas pequenos — não são defeitos de código gerado por IA
  em projetos reais, que continua por testar.
- Os casos de teste vêm do próprio conjunto; um certificado feito por um
  utilizador real teria os casos que esse utilizador declarasse.
- Continua a faltar: testadores externos, projetos Lean com vários
  ficheiros/Mathlib, e defeitos de código de IA recolhidos fora de casa.

## Ficheiros

- `run_quixbugs.py` — o corredor do benchmark (retoma de onde parou;
  guarda resultados à medida que avança).
- `results_quixbugs.json` — resultados completos por programa.
- Dados: cópia do QuixBugs em
  `~/workspace/goals/radar-de-pr-mios-e-bounties-pouco-explorados/hidden_files/QuixBugs`.
