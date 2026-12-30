# ReVerify v0

**Verificação independente de código e provas matemáticas gerados por IA.**

Versão 0, construída localmente a 29 de dezembro de 2026 como primeiro
artefacto do projeto ReVerify (proposta ao Research Software Catalyst Fund;
o projeto continua independentemente do resultado dessa candidatura).
**Fase 2 concluída no mesmo dia**: banco de defeitos alargado (154
defeitos medidos), mecanismo de propriedades declaradas (nível L2) e
verificador Lean funcional (nível L3) — ver `EVIDENCE.md` e
`benchmark/RESULTS.md`. Nada nesta pasta foi publicado.

Licenças: software sob MIT (`LICENSE-MIT.txt`); documentos, especificação,
dados do banco de defeitos e material de ensino sob CC BY 4.0
(`LICENSE-CC-BY-4.0.txt`).

## O problema: quem gera não deve ser quem testa

Agentes de IA escrevem hoje código de investigação, testes e provas
matemáticas muito depressa. O ponto fraco é a confiança: se o mesmo agente
que escreve o código escreve também os testes, os testes repetem muitas
vezes o mesmo mal-entendido do código — e um teste verde prova pouco. O
mesmo acontece com provas formais que só compilam na máquina do autor.

O ReVerify não gera nada. Faz a segunda verificação, independente por
desenho: recebe uma **afirmação** e um **certificado** que diz exatamente
como a verificar, copia os ficheiros para um ambiente limpo, volta a correr
tudo como caixa negra, e emite um **relatório de confiança** que diz o que
foi verificado, o que **não** foi, e com que força (níveis L0–L3). Nunca
emite um "aprovado" genérico.

## Correr a demonstração (menos de uma hora; na prática, minutos)

Requer apenas Python 3 (biblioteca padrão, nada para instalar):

```bash
cd code

# 1. Criar um certificado a partir do exemplo correto (lado de quem gera)
python3 reverify.py create \
  --source ../examples/soma-quadrados/correto \
  --out ../examples/soma-quadrados/cert-correto.json \
  --id soma-quadrados-correto \
  --claim-text "A soma dos quadrados de 1 a 10 é 385." \
  --command "python3 program.py" --checker checker.py

# 2. Verificar o programa correto (lado independente) -> PASS em L2
python3 reverify.py verify \
  --source ../examples/soma-quadrados/correto \
  --cert ../examples/soma-quadrados/cert-correto.json \
  --report ../examples/soma-quadrados/relatorio-correto.md

# 3. Verificar a submissão defeituosa contra o mesmo certificado -> FAIL em L0
python3 reverify.py verify \
  --source ../examples/soma-quadrados/defeituoso \
  --cert ../examples/soma-quadrados/cert-correto.json \
  --report ../examples/soma-quadrados/relatorio-defeituoso.md

# 4. Testes da própria ferramenta (12 testes, incl. propriedades e Lean)
python3 test_reverify.py

# 5. Banco de defeitos completo (154 defeitos + 154 controlos)
python3 ../benchmark/generate_cases.py   # regenera o banco expandido
python3 ../benchmark/score_benchmark.py  # corre tudo e escreve RESULTS.md

# 6. Verificador Lean: exemplo correto (PASS em L3) e variante com
#    axioma escondido (FAIL) — requer a toolchain Lean local
python3 reverify.py verify --source ../lean/examples/correto \
  --cert ../lean/examples/cert-correto.json \
  --report ../lean/examples/relatorio-correto.md
python3 reverify.py verify --source ../lean/examples/defeituoso \
  --cert ../lean/examples/cert-defeituoso.json \
  --report ../lean/examples/relatorio-defeituoso.md
```

Os relatórios gerados estão guardados em `examples/soma-quadrados/` e os
resultados do banco em `benchmark/RESULTS.md`.

## Estrutura

| Pasta/ficheiro | Conteúdo |
|---|---|
| `SPEC.md` | Especificação do formato de certificado v1. |
| `code/reverify.py` | A ferramenta de linha de comandos (ficheiro único, só biblioteca padrão). |
| `code/certificate.schema.json` | Esquema JSON do certificado v1. |
| `code/test_reverify.py` | Testes automáticos da ferramenta (12 testes, incl. propriedades declaradas e caminho Lean). |
| `examples/soma-quadrados/` | Exemplo trabalhado completo: programa correto, variante defeituosa, certificado e os dois relatórios. |
| `benchmark/` | Banco de defeitos: mini-banco v1 (12 defeitos, 5 classes) + banco expandido da Fase 2 (142 defeitos, 22 classes, gerador sistemático validado por execução), scripts de geração/pontuação e resultados medidos. |
| `lean/DESIGN.md` | Verificador Lean: desenho, interface e estado da implementação mínima funcional. |
| `lean/examples/` | Exemplo Lean autónomo (sem Mathlib): teorema correto com PASS em L3 e variante com axioma escondido rejeitada, com certificados e relatórios. |
| `EVIDENCE.md` | Registo da execução: comandos, versões, tempos e resultados medidos, incluindo falhas. |

## Níveis de veredito

- **L0** — não verificado, ou a verificação falhou.
- **L1** — reproduzido em máquina limpa: hashes conferem, comando repetido
  em ambiente limpo, saída e código de saída iguais aos do certificado.
- **L2** — L1 mais verificações de propriedades independentes, escritas a
  partir da afirmação e não da implementação, aprovadas. Dois mecanismos:
  um ficheiro `checker` separado, ou **propriedades declaradas no
  certificado** (invocações extra com resultados esperados derivados da
  afirmação, executadas pelo próprio verificador) — é este mecanismo que
  apanha defeitos que reproduzem o caso registado mas quebram a afirmação
  noutras entradas.
- **L3** — prova verificada por um núcleo fiável (kernel do Lean), com os
  axiomas usados listados e comparados com os permitidos. **Desde a Fase 2
  o caminho Lean está implementado** (`lean/DESIGN.md`, exemplos em
  `lean/examples/`).

Um relatório nunca mostra um nível acima do que a evidência suporta e traz
sempre a secção obrigatória **"Not verified"**.

## Limites honestos desta versão

- A verificação L1 prova que os ficheiros registados reproduzem o resultado
  registado — não prova que o resultado está certo. Um certificado criado a
  partir de código defeituoso passa em L1; é o nível L2 (propriedades
  independentes) que estreita essa falha.
- O banco da Fase 2 tem 154 defeitos (142 deles gerados por mutações
  sistemáticas validadas por execução, 33 dos quais invisíveis à
  reprodução simples e só apanhados por propriedades declaradas) e mediu
  100% de deteção com 0 falsos positivos — **mas** o banco é gerado por
  nós e cada defeito só entra se for apanhável pelas entradas declaradas;
  a taxa mede o mecanismo, não a generalização para código real de
  terceiros. Defeitos externos continuam convidados e por testar.
- Os dois tipos de afirmação estão implementados (`python-result` e
  `lean-proof`), mas o caminho Lean é mínimo: ficheiro principal único,
  exemplo autónomo sem dependências, sem pins estritos de toolchain.
- Não há utilizadores externos ainda; as metas de usabilidade da proposta
  (5 testadores, primeira verificação em menos de uma hora) estão por
  testar com pessoas reais.
- A ferramenta corre comandos registados em certificados: como qualquer
  executor, só deve correr certificados de fontes em que se confia o
  suficiente para executar o comando declarado — a verificação corre em
  diretório temporário com ambiente mínimo, mas não é uma sandbox de
  segurança.

## Divulgação de assistência de IA

Esta ferramenta, a especificação, os exemplos e esta documentação foram
construídos com assistência de IA (Muse), sob direção e aprovação humana,
e sujeitos às próprias verificações do projeto: os testes automáticos e o
banco de defeitos acima foram executados e os resultados registados em
`EVIDENCE.md`. É também esse o assunto do projeto: trabalho gerado por IA
precisa de verificação que não partilhe os pontos cegos de quem gerou —
aqui, quem decide cada veredito são mecanismos determinísticos (hashes,
reexecução em ambiente limpo, comparação de saída, propriedades escritas a
partir da afirmação), nunca um modelo.
