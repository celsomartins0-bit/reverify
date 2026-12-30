# Banco de defeitos — resultados medidos (Fase 2)

Corrida completa em 23.553s. Ferramenta: ReVerify (Fase 2), Python 3.12.3. Banco: mini-banco v1 (12 defeitos) + banco expandido gerado por mutações sistemáticas validadas por execução (`generate_cases.py`, semente fixa), cada defeito com o programa correto correspondente como controlo limpo.

- Defeitos inseridos: 154; detetados: 154 (**taxa de deteção 100.0%**)
- Controlos limpos: 154; falsos positivos: 0 (**taxa de falsos positivos 0.0%**)
- Canal L1 (a reprodução simples apanha): 121/121 detetados
- Canal L2 (só as propriedades declaradas apanham; a reprodução simples não apanha): 33/33 detetados

## Por classe de defeito

| Classe | Defeitos | Detetados | Taxa | Falsos positivos |
|---|---|---|---|---|
| boundary_condition | 3 | 3 | 100% | 0/3 |
| case_handling | 2 | 2 | 100% | 0/2 |
| constant_offset | 11 | 11 | 100% | 0/11 |
| constant_output | 1 | 1 | 100% | 0/1 |
| duplicate_handling | 10 | 10 | 100% | 0/10 |
| median_rule | 1 | 1 | 100% | 0/1 |
| missing_element | 16 | 16 | 100% | 0/16 |
| off_by_one | 23 | 23 | 100% | 0/23 |
| sentinel_value | 1 | 1 | 100% | 0/1 |
| sign_flip | 13 | 13 | 100% | 0/13 |
| stale_output | 21 | 21 | 100% | 0/21 |
| swapped_vars | 5 | 5 | 100% | 0/5 |
| tie_break | 1 | 1 | 100% | 0/1 |
| truncation | 1 | 1 | 100% | 0/1 |
| whitespace_handling | 1 | 1 | 100% | 0/1 |
| wrong_aggregation | 5 | 5 | 100% | 0/5 |
| wrong_comparison | 7 | 7 | 100% | 0/7 |
| wrong_initial | 14 | 14 | 100% | 0/14 |
| wrong_key | 1 | 1 | 100% | 0/1 |
| wrong_operator | 13 | 13 | 100% | 0/13 |
| wrong_order | 3 | 3 | 100% | 0/3 |
| zero_handling | 1 | 1 | 100% | 0/1 |

## Defeitos NÃO apanhados (todos, com a razão provável)

- Nenhum: todos os defeitos do banco foram apanhados nesta corrida. Ver a leitura honesta abaixo antes de citar este número.

## Caso a caso

- sf1 (sign_flip, v1): defeito detetado, canal L1; controlo ok
- sf2 (sign_flip, v1): defeito detetado, canal L1; controlo ok
- sf3 (sign_flip, v1): defeito detetado, canal L1; controlo ok
- ob1 (off_by_one, v1): defeito detetado, canal L1; controlo ok
- ob2 (off_by_one, v1): defeito detetado, canal L1; controlo ok
- ob3 (off_by_one, v1): defeito detetado, canal L1; controlo ok
- sv1 (swapped_vars, v1): defeito detetado, canal L1; controlo ok
- sv2 (swapped_vars, v1): defeito detetado, canal L1; controlo ok
- st1 (stale_output, v1): defeito detetado, canal L1; controlo ok
- st2 (stale_output, v1): defeito detetado, canal L1; controlo ok
- wo1 (wrong_operator, v1): defeito detetado, canal L1; controlo ok
- wo2 (wrong_operator, v1): defeito detetado, canal L1; controlo ok
- countocc-01 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- rangecount-01 (boundary_condition, expandido): defeito detetado, canal L2; controlo ok
- average-01 (truncation, expandido): defeito detetado, canal L2; controlo ok
- firstindex-03 (wrong_comparison, expandido): defeito detetado, canal L1; controlo ok
- firstindex-05 (stale_output, expandido): defeito detetado, canal L2; controlo ok
- vowels-01 (case_handling, expandido): defeito detetado, canal L2; controlo ok
- firstindex-06 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- sortjoin-07 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- product-05 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- reverse-02 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- palindrome-02 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- counteven-07 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- countge-08 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- counteven-06 (missing_element, expandido): defeito detetado, canal L2; controlo ok
- maxdiff-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- counteven-02 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- subchain-05 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- dotprod-02 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- product-08 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- median-04 (wrong_aggregation, expandido): defeito detetado, canal L1; controlo ok
- secondmax-06 (missing_element, expandido): defeito detetado, canal L2; controlo ok
- subchain-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- sortjoin-05 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- sumsq-03 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- sum-05 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- vowels-06 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- average-02 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- counteven-08 (zero_handling, expandido): defeito detetado, canal L2; controlo ok
- longestword-05 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- countge-07 (missing_element, expandido): defeito detetado, canal L2; controlo ok
- longestword-04 (wrong_initial, expandido): defeito detetado, canal L2; controlo ok
- average-06 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- wordcount-01 (whitespace_handling, expandido): defeito detetado, canal L2; controlo ok
- wordcount-04 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- subchain-06 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- sum-07 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- average-04 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- sum-03 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- reverse-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- wordcount-05 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- secondmax-05 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- palindrome-01 (case_handling, expandido): defeito detetado, canal L2; controlo ok
- subchain-07 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- sum-02 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- dotprod-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- average-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- secondmax-02 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- wordcount-02 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- average-05 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- vowels-05 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- countge-04 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- dotprod-01 (swapped_vars, expandido): defeito detetado, canal L1; controlo ok
- sum-04 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- altsum-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- median-01 (median_rule, expandido): defeito detetado, canal L2; controlo ok
- dotprod-04 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- sum-06 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- altsum-06 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- subchain-01 (swapped_vars, expandido): defeito detetado, canal L1; controlo ok
- product-07 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- maxdiff-04 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- rangecount-04 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- longestword-01 (wrong_comparison, expandido): defeito detetado, canal L1; controlo ok
- maxdiff-06 (missing_element, expandido): defeito detetado, canal L2; controlo ok
- countocc-05 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- sortjoin-06 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- palindrome-05 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- product-01 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- median-06 (wrong_aggregation, expandido): defeito detetado, canal L2; controlo ok
- dotprod-05 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- maxdiff-05 (wrong_aggregation, expandido): defeito detetado, canal L1; controlo ok
- secondmax-03 (wrong_aggregation, expandido): defeito detetado, canal L1; controlo ok
- counteven-05 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- rangecount-06 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- rangecount-03 (wrong_comparison, expandido): defeito detetado, canal L1; controlo ok
- product-06 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- sum-01 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- sumsq-08 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- countocc-07 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- secondmax-04 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- product-02 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- altsum-01 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- sumsq-05 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- altsum-02 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- subchain-04 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- countge-06 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- secondmax-01 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- product-03 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- altsum-07 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- firstindex-04 (sentinel_value, expandido): defeito detetado, canal L2; controlo ok
- firstindex-02 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- countocc-02 (wrong_comparison, expandido): defeito detetado, canal L1; controlo ok
- sortjoin-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- rangecount-02 (boundary_condition, expandido): defeito detetado, canal L2; controlo ok
- countocc-06 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- vowels-02 (wrong_comparison, expandido): defeito detetado, canal L1; controlo ok
- palindrome-03 (constant_output, expandido): defeito detetado, canal L2; controlo ok
- sortjoin-01 (wrong_order, expandido): defeito detetado, canal L1; controlo ok
- longestword-03 (off_by_one, expandido): defeito detetado, canal L2; controlo ok
- sortjoin-02 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- sumsq-07 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- altsum-04 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- reverse-04 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- wordcount-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- median-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- maxdiff-01 (swapped_vars, expandido): defeito detetado, canal L1; controlo ok
- subchain-02 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- vowels-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- average-07 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- countocc-03 (off_by_one, expandido): defeito detetado, canal L2; controlo ok
- sumsq-01 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- counteven-03 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- rangecount-05 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- countge-05 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- longestword-06 (wrong_aggregation, expandido): defeito detetado, canal L1; controlo ok
- maxdiff-02 (wrong_operator, expandido): defeito detetado, canal L1; controlo ok
- dotprod-06 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- sumsq-02 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- maxdiff-07 (sign_flip, expandido): defeito detetado, canal L1; controlo ok
- sumsq-04 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- countocc-04 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- rangecount-07 (missing_element, expandido): defeito detetado, canal L2; controlo ok
- altsum-05 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- counteven-01 (wrong_comparison, expandido): defeito detetado, canal L1; controlo ok
- firstindex-01 (tie_break, expandido): defeito detetado, canal L2; controlo ok
- longestword-02 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- sortjoin-04 (wrong_key, expandido): defeito detetado, canal L2; controlo ok
- countge-01 (boundary_condition, expandido): defeito detetado, canal L2; controlo ok
- vowels-04 (wrong_initial, expandido): defeito detetado, canal L1; controlo ok
- median-05 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- product-04 (constant_offset, expandido): defeito detetado, canal L1; controlo ok
- sumsq-06 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- dotprod-07 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- reverse-05 (wrong_order, expandido): defeito detetado, canal L1; controlo ok
- palindrome-04 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- sum-08 (duplicate_handling, expandido): defeito detetado, canal L2; controlo ok
- subchain-08 (missing_element, expandido): defeito detetado, canal L1; controlo ok
- countge-03 (off_by_one, expandido): defeito detetado, canal L1; controlo ok
- reverse-01 (stale_output, expandido): defeito detetado, canal L1; controlo ok
- countge-02 (wrong_comparison, expandido): defeito detetado, canal L1; controlo ok
- median-02 (wrong_order, expandido): defeito detetado, canal L1; controlo ok
- counteven-04 (stale_output, expandido): defeito detetado, canal L1; controlo ok

## Leitura honesta destes números

O banco foi gerado por mutações do nosso próprio código e cada caso foi validado por execução antes de entrar: um defeito só entra se diferir do correto na entrada registada ou em pelo menos uma entrada de propriedade. Por construção, portanto, a taxa de deteção mede se o mecanismo de verificação (reprodução + propriedades declaradas) funciona de ponta a ponta e classifica bem o canal — não mede a taxa que se deve esperar em código real de terceiros, onde os defeitos não foram desenhados para serem apanháveis pelas propriedades declaradas. Os alvos da proposta (≥80% nas classes cobertas, ≤5% de falsos positivos) só serão testes a sério com defeitos externos e código que não escrevemos. O que esta fase prova: o canal L2 existe e apanha defeitos que a reprodução simples confirma como bons; o que ainda não prova: generalização para defeitos não antecipados.

Números reproduzíveis correndo `python3 generate_cases.py` (regenera o banco) e `python3 score_benchmark.py`.
