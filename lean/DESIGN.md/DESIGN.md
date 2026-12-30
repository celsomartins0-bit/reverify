# Verificador Lean — desenho, interface e implementação mínima (Fase 2)

Status: **implementado na versão mínima funcional (Fase 2, 29 dez 2026).**
O caminho Lean do verificador está em `../code/reverify.py`
(`verify_lean`): recompila a prova em diretório limpo com a toolchain Lean
local, extrai os axiomas com `#print axioms` numa cópia de auditoria e só
emite **L3** quando a recompilação é aceite e todos os axiomas usados
estão na lista permitida do certificado. Exemplos de ponta a ponta em
`examples/` (teorema correto → PASS L3; variante com axioma escondido →
FAIL, axioma `cheat` fora da lista permitida). Continuam fora desta
implementação: pins completos de dependências e qualquer uso do pacote de
auditoria matemática existente (ver secção 4).

Licença deste documento: CC BY 4.0.

## 1. Objetivo

Para afirmações do tipo `lean-proof` — "este ficheiro prova este teorema,
sem axiomas além dos listados" — a verificação independente é a mais forte
que o ReVerify oferece, porque quem decide não é o ReVerify nem um modelo:
é o **núcleo (kernel) do Lean**, um verificador pequeno e fiável, externo a
quem gerou a prova. Se o núcleo aceitar e os axiomas forem só os declarados,
o veredito é **L3**.

## 2. Interface com o certificado v1

Um certificado `lean-proof` usa os mesmos campos do formato v1, com estas
convenções:

| Campo | Convenção para `lean-proof` |
|---|---|
| `claim.text` | O enunciado do teorema em linguagem simples, exatamente como aparece no ficheiro. |
| `files[]` | O ficheiro (ou ficheiros) da prova, com `role: "proof"`, e ficheiros de dados com `role: "data"`. |
| `command` | O comando exato de compilação/verificação (por exemplo, a invocação do projeto Lean fixada por versões). |
| `expected.stdout` | A saída registada da verificação, incluindo a lista de axiomas reportada. |
| `not_verified[]` | Tem de incluir, no mínimo: "se o enunciado é o teorema certo a provar não foi revisto" e "a novidade/prioridade do resultado não é afirmada nem verificada por este certificado". |

Campos adicionais, **já no esquema v1 desde a Fase 2**: o objeto `lean`
do certificado traz `file`, `theorem`, `statement` (opcional) e
`allowed_axioms` — a lista declarada de axiomas admissíveis, que o
verificador compara com a lista efetivamente usada. A versão exata do Lean
é registada no relatório a partir da toolchain encontrada; pins completos
de dependências continuam previstos para a versão financiada.

## 3. Procedimento de verificação (desenho)

1. Confirmar os hashes de todos os ficheiros do certificado.
2. Copiar para um ambiente limpo e efetivamente isolado (sem rede, sem
   credenciais, sem documentos privados), com as versões de ferramentas
   fixadas no certificado.
3. Recompilar a prova de raiz nesse ambiente.
4. Extrair a lista de axiomas efetivamente usados (no Lean, via
   `#print axioms`) e compará-la com a lista declarada no certificado.
5. Emitir o relatório de confiança: **L3** apenas se a recompilação for
   aceite pelo núcleo e os axiomas forem exatamente os declarados; caso
   contrário, o nível que a evidência suportar, com a falha registada.
6. Registar o manifesto completo: hashes, versões, comandos, tempos e saída
   integral da compilação.

## 4. Exemplo L3 futuro: o pacote de auditoria matemática existente

Existe já, localmente, um pacote de auditoria de uma classificação
matemática formalizada em Lean (classificação de soluções de uma equação
diofantina), com 184 ficheiros e hashes reverificados e um registo completo
de compilação em ambiente isolado. É o candidato natural a primeiro exemplo
trabalhado L3 do ReVerify, porque foi produzido exatamente pelo fluxo que o
ReVerify quer tornar reutilizável: trabalho gerado com assistência de IA,
verificado por recompilação independente e por auditoria externa.

Limites claros deste esboço:

- O pacote **não foi copiado** para este projeto e nada dele é publicado
  aqui.
- Este documento **não faz qualquer afirmação de novidade ou prioridade**
  sobre esse resultado matemático.
- As decisões de publicação, casa pública e licença desse pacote são do
  autor e estão **pendentes**; até serem tomadas, o pacote serve apenas
  como referência local de desenho.
- Nenhuma compilação nova foi executada nesta etapa; os números citados
  (184 ficheiros, hashes reverificados) são os do registo de auditoria já
  existente, não uma medição nova do ReVerify v0.

## 5. Estado e o que falta

Feito na Fase 2 (medido, ver `../EVIDENCE.md`):

- Objeto `lean` no esquema v1, com lista declarada de axiomas.
- Extração automática de axiomas (`#print axioms` em cópia de auditoria) e
  comparação com a lista declarada; L3 só com recompilação aceite e
  axiomas dentro da lista.
- Recompilação em diretório limpo com ambiente mínimo, usando a toolchain
  Lean 4.36.0 instalada localmente (apenas o binário; nenhum código de
  terceiros foi compilado).
- Exemplo trabalhado L3 completo e autónomo (sem Mathlib), mais a variante
  defeituosa rejeitada — `examples/relatorio-correto.md` e
  `examples/relatorio-defeituoso.md`.

Por fazer:

- Pins completos de versão/dependências no certificado e verificação
  estrita da toolchain contra o pin.
- Projetos Lean com vários ficheiros e dependências (o caminho atual
  compila o ficheiro principal do certificado; o exemplo é autónomo).
- Um exemplo L3 sobre o pacote de auditoria matemática existente, só
  depois de o autor decidir publicação e licença desse pacote (a
  reprodução integral dele numa segunda máquina continua pendente — risco
  conhecido e declarado, não escondido).
