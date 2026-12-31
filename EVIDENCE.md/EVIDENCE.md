# ReVerify v0 — registo de execução (evidência)

Data: 29 de dezembro de 2026. Ambiente: Linux 7.0.0-58-generic x86_64,
Python 3.12.3, ReVerify 0.1.0. Tudo executado localmente; nada publicado,
nada submetido, nenhuma conta criada, nenhum código de terceiros executado.

## Comandos executados e resultados

### 1. Demonstração (exemplo soma dos quadrados)

```
python3 code/reverify.py create --source examples/soma-quadrados/correto \
  --out examples/soma-quadrados/cert-correto.json \
  --id soma-quadrados-correto \
  --claim-text "A soma dos quadrados de 1 a 10 é 385." \
  --command "python3 program.py" --checker checker.py --seed 0
→ certificado escrito; corrida do lado do gerador: exit 0 em 0,028s,
  stdout_sha256 5476dba1f4bd59f1444ca1fd0770c1db808311b772f7685b3ff60ad7956418a8

python3 code/reverify.py verify --source examples/soma-quadrados/correto \
  --cert examples/soma-quadrados/cert-correto.json \
  --report examples/soma-quadrados/relatorio-correto.md
→ PASS em L2 (exit 0). Relatório em examples/soma-quadrados/relatorio-correto.md

python3 code/reverify.py verify --source examples/soma-quadrados/defeituoso \
  --cert examples/soma-quadrados/cert-correto.json \
  --report examples/soma-quadrados/relatorio-defeituoso.md
→ FAIL em L0 (exit 1): hash mismatch em program.py e checker.py em falta.
  Relatório em examples/soma-quadrados/relatorio-defeituoso.md
```

### 2. Testes automáticos da ferramenta

```
python3 code/test_reverify.py
→ Ran 8 tests in 0.333s — OK (8/8 a passar; tempo total de parede 0,461s)
```

Cobertura: programa correto passa em L1; saída errada falha em L0; ficheiro
adulterado falha por hash; ficheiro em falta falha; checker independente a
passar eleva a L2; checker a falhar (resultado registado defeituoso) baixa
para L0; relatório contém sempre a secção obrigatória "Not verified"; o
esquema JSON exige o campo `not_verified`.

### 3. Mini-banco de defeitos

```
python3 benchmark/score_benchmark.py
→ 12 defeitos, 12 detetados (taxa de deteção 100%)
→ 12 controlos limpos, 0 falsos positivos (taxa 0%)
→ tempo total 1,696s
```

Detalhe por classe em `benchmark/RESULTS.md` e `benchmark/results.json`:
sign_flip 3/3, off_by_one 3/3, swapped_vars 2/2, stale_output 2/2,
wrong_operator 2/2.

**Leitura honesta destes números:** o banco é pequeno (12 defeitos) e todos
os defeitos inseridos alteram a saída para a entrada registada, que é
exatamente o que a deteção por reprodução (L1) apanha. Isto mede que o
mecanismo funciona de ponta a ponta; não mede ainda a taxa realista da
proposta (alvo: ≥80% em ≥120 defeitos, incluindo defeitos que a reprodução
simples não apanha e que só propriedades independentes, L2, detetam).

## O que não foi executado nesta etapa (v0)

- Nenhuma compilação Lean nova (o verificador Lean é desenho:
  `lean/DESIGN.md`).
- Nenhum código de terceiros.
- Nenhum teste com utilizadores externos.
- Nenhuma publicação, submissão ou contacto externo.

---

# Fase 2 — registo de execução (29 de dezembro de 2026)

Ambiente: o mesmo da v0 (Linux, Python 3.12.3) mais a toolchain Lean
4.36.0 instalada localmente (binário apenas; nenhum código de terceiros
foi compilado — os exemplos Lean são nossos e autónomos, sem Mathlib).
Tudo local; nada publicado, submetido ou contactado.

## A. Banco de defeitos alargado

```
python3 benchmark/generate_cases.py
→ OK: 142 defeitos gerados e validados (109 canal L1, 33 canal L2)
  a partir de 21 tarefas. Tempo ~20s.
  Geração: mutações sistemáticas (substituição de uma expressão) sobre
  programas de 5 famílias (aritmética 53, cadeias 27, ordenação 26,
  contagem 23, procura 13), 22 classes de defeito, semente fixa 20261229.
  Validação por execução: cada defeito corre sem erro em todas as
  entradas e o canal calculado (L1/L2) tem de coincidir com o declarado;
  5 casos foram corrigidos durante a geração (2 canais reclassificados
  para L2, 2 inicializações de variável em falta, 1 entrada degenerada).

python3 benchmark/score_benchmark.py
→ 154 defeitos (142 expandidos + 12 do mini-banco v1), 154 detetados
  (taxa de deteção 100%)
→ 154 controlos limpos, 0 falsos positivos (taxa 0%)
→ tempo total 23,6s
→ canal L1: 121/121 detetados; canal L2: 33/33 detetados
→ canal real de cada deteção = canal declarado em 154/154 casos
→ controlos: 142 passam em L2 (com propriedades), 12 em L1 (v1)
```

Detalhe por classe e leitura honesta em `benchmark/RESULTS.md`:
a taxa de 100% mede o mecanismo de ponta a ponta (o banco é nosso e cada
defeito só entra se for apanhável pelas entradas declaradas) — não é uma
estimativa da taxa em código real de terceiros.

Mecanismo L2 implementado na ferramenta: campo `properties` no
certificado (invocações extra com resultados esperados escritos a partir
da afirmação), executado pelo próprio verificador no diretório limpo;
formato documentado em `SPEC.md` e no esquema JSON.

## B. Verificador Lean real (mínimo funcional)

Toolchain: Lean 4.36.0 (commit 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9,
Release), encontrada localmente; o verificador regista binário e versão
no relatório.

```
python3 code/reverify.py create --source lean/examples/correto \
  --out lean/examples/cert-correto.json --id lean-add-comm-correto \
  --claim-type lean-proof --command "<lean> proof.lean" \
  --theorem add_comm_example --allowed-axioms "" --lean-file proof.lean
→ certificado escrito; corrida do gerador: exit 0

python3 code/reverify.py verify --source lean/examples/correto \
  --cert lean/examples/cert-correto.json \
  --report lean/examples/relatorio-correto.md
→ PASS em L3 (exit 0): kernel aceitou; axiomas usados: [] (0,46s)

python3 code/reverify.py verify --source lean/examples/defeituoso \
  --cert lean/examples/cert-defeituoso.json \
  --report lean/examples/relatorio-defeituoso.md
→ FAIL em L0 (exit 1): "axioms used but not allowed by the certificate:
  ['cheat']" — a variante compila, mas prova o teorema a partir de um
  axioma escondido declarado no próprio ficheiro.
```

## Testes automáticos (v0 + Fase 2)

```
python3 code/test_reverify.py
→ Ran 12 tests — OK (12/12). Tempos observados: 3,5s a 11,3s
  (a variação é o arranque da toolchain Lean nos 2 testes L3).
```

Novos: propriedades declaradas aprovam em L2; propriedades apanham um
defeito mascarado (duplicados ignorados) que reproduz o caso registado;
prova Lean correta passa em L3 sem axiomas; prova com axioma escondido é
rejeitada. Os 8 testes da v0 continuam a passar e a demonstração
soma-quadrados continua PASS em L2 / FAIL em L0, como na v0.

## Fase 3 — benchmark externo QuixBugs (30 dez 2026)

Primeira medição contra defeitos de fora: o conjunto público QuixBugs
(31 programas com casos de teste utilizáveis, defeitos reais de uma
linha escritos por outras pessoas). Certificado por programa: 1 caso
registado + até 4 propriedades declaradas (casos seguintes do conjunto);
limite de 15 s por corrida.

```
python3 benchmark/external_quixbugs/run_quixbugs.py <QuixBugs>
→ 30/31 defeitos externos detetados (12 em L1, 18 só em L2)
→ 31 controlos (versões corretas), 0 falsos positivos
→ único falhanço: lis — o defeito só diverge a partir do 9.º caso de
  teste e o certificado declarava os primeiros 5 (limite de cobertura
  dos casos declarados, verificado à parte)
```

Detalhe: `benchmark/external_quixbugs/RESULTS.md` e
`benchmark/external_quixbugs/results_quixbugs.json`. Leitura honesta:
defeitos externos e reais, mas "de manual", em programas pequenos; não
são defeitos de código de IA em projetos reais, que continua por testar.

## O que não foi executado nesta fase

- Nenhum código de terceiros; o manuscrito e o pacote de auditoria da
  investigação matemática não foram usados nem copiados (o exemplo Lean
  é autónomo e escrito por nós).
- Nenhum projeto Lean com dependências/Mathlib; sem pins estritos de
  toolchain no certificado.
- Nenhum teste com utilizadores externos.
- Nenhuma publicação, submissão ou contacto externo.
