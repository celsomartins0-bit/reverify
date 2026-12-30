#!/usr/bin/env python3
"""Gera o banco de defeitos alargado da Fase 2 (cases_expanded.json).

Método: para cada tarefa (programa pequeno e determinístico, de vários
tipos — aritmética, ordenação, procura, contagem, cadeias), os defeitos são
mutações sistemáticas de uma única expressão do programa correto
(substituição textual verificada). Cada caso declara o canal de deteção
esperado:

  L1 — o defeito altera a saída no caso registado (a reprodução simples
       apanha-o);
  L2 — o defeito NÃO altera a saída no caso registado; só uma propriedade
       declarada (outra entrada, com o resultado esperado escrito a partir
       da afirmação) o apanha.

O gerador valida cada caso executando o programa correto e o defeituoso em
todas as entradas (registada + propriedades), com aritmética/saída exatas:
o defeituoso tem de correr sem erro em todas, o canal calculado tem de
coincidir com o declarado, e um defeito L2 tem de diferir em pelo menos
uma propriedade. Se alguma validação falhar, o gerador aborta com erro —
nenhum caso entra no banco sem ser confirmado executável.

Semente fixa: 20261229 (a geração é determinística; a semente está
registada nos metadados e a ordem dos casos é baralhada com ela).
Uso: python3 generate_cases.py  →  escreve cases_expanded.json
Só biblioteca padrão. Executa apenas código nosso, em diretórios
temporários, com o ambiente limpo do ReVerify.
"""

import importlib.util
import json
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL_PATH = os.path.join(HERE, "..", "code", "reverify.py")
spec = importlib.util.spec_from_file_location("reverify", TOOL_PATH)
reverify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reverify)

SEED = 20261229

HDR = "import sys\nvals = [int(x) for x in sys.argv[1].split(',')]\n"
HDR_T = HDR + "target = int(sys.argv[2])\n"


def M(src, old, new):
    """Mutação por substituição: falha ruidosamente se o padrão não existir."""
    assert old in src, f"padrão de mutação ausente: {old!r}"
    out = src.replace(old, new, 1)
    assert out != src
    return out


TASKS = []


def task(tid, family, claim, correct, recorded, properties, mutants):
    TASKS.append({
        "id": tid, "family": family, "claim": claim, "correct": correct,
        "recorded_args": recorded, "property_args": properties,
        "mutants": mutants,  # lista de (classe, fonte_defeituosa, canal)
    })


# ---------------------------------------------------------------- aritmética
src = HDR + "total = 0\nfor v in vals:\n    total = total + v\nprint(total)\n"
task("sum", "arithmetic", "A soma de todos os elementos, incluindo repetidos.",
     src, ["3,1,4,5,9"], [["5,5,2"], ["0,7,0,3"]], [
        ("wrong_operator", M(src, "total + v", "total * v"), "L1"),
        ("wrong_initial", M(src, "total = 0", "total = 1"), "L1"),
        ("sign_flip", M(src, "print(total)", "print(-total)"), "L1"),
        ("constant_offset", M(src, "print(total)", "print(total + 1)"), "L1"),
        ("off_by_one", M(src, "for v in vals:", "for v in vals[:-1]:"), "L1"),
        ("missing_element", M(src, "for v in vals:", "for v in vals[1:]:"), "L1"),
        ("stale_output", M(src, "    total = total + v\nprint(total)",
                           "    prev = total\n    total = total + v\nprint(prev)"), "L1"),
        ("duplicate_handling", M(src, "for v in vals:", "for v in set(vals):"), "L2"),
     ])

src = HDR + "total = 0\nfor v in vals:\n    total = total + v * v\nprint(total)\n"
task("sumsq", "arithmetic", "A soma dos quadrados de todos os elementos, incluindo repetidos.",
     src, ["1,2,3,4"], [["2,2,3"], ["0,5,0"]], [
        ("wrong_operator", M(src, "v * v", "v + v"), "L1"),
        ("wrong_initial", M(src, "total = 0", "total = 1"), "L1"),
        ("sign_flip", M(src, "print(total)", "print(-total)"), "L1"),
        ("constant_offset", M(src, "print(total)", "print(total + 1)"), "L1"),
        ("off_by_one", M(src, "for v in vals:", "for v in vals[:-1]:"), "L1"),
        ("missing_element", M(src, "for v in vals:", "for v in vals[1:]:"), "L1"),
        ("stale_output", M(src, "    total = total + v * v\nprint(total)",
                           "    prev = total\n    total = total + v * v\nprint(prev)"), "L1"),
        ("duplicate_handling", M(src, "for v in vals:", "for v in set(vals):"), "L2"),
     ])

src = HDR + "total = 1\nfor v in vals:\n    total = total * v\nprint(total)\n"
task("product", "arithmetic", "O produto de todos os elementos, incluindo repetidos.",
     src, ["2,3,4"], [["5,5"], ["0,7,3"]], [
        ("wrong_operator", M(src, "total * v", "total + v"), "L1"),
        ("wrong_initial", M(src, "total = 1", "total = 2"), "L1"),
        ("sign_flip", M(src, "print(total)", "print(-total)"), "L1"),
        ("constant_offset", M(src, "print(total)", "print(total + 1)"), "L1"),
        ("off_by_one", M(src, "for v in vals:", "for v in vals[:-1]:"), "L1"),
        ("missing_element", M(src, "for v in vals:", "for v in vals[1:]:"), "L1"),
        ("stale_output", M(src, "    total = total * v\nprint(total)",
                           "    prev = total\n    total = total * v\nprint(prev)"), "L1"),
        ("duplicate_handling", M(src, "for v in vals:", "for v in set(vals):"), "L2"),
     ])

src = HDR + "acc = vals[0]\nfor v in vals[1:]:\n    acc = acc - v\nprint(acc)\n"
task("subchain", "arithmetic", "O primeiro elemento menos todos os seguintes, por ordem.",
     src, ["20,3,4,2"], [["10,1,1"], ["5,0,5"]], [
        ("swapped_vars", M(src, "acc - v", "v - acc"), "L1"),
        ("wrong_operator", M(src, "acc - v", "acc + v"), "L1"),
        ("off_by_one", M(src, "vals[1:]", "vals[2:]"), "L1"),
        ("sign_flip", M(src, "print(acc)", "print(-acc)"), "L1"),
        ("stale_output", M(src, "    acc = acc - v\nprint(acc)",
                           "    prev = acc\n    acc = acc - v\nprint(prev)"), "L1"),
        ("wrong_initial", M(src, "acc = vals[0]", "acc = 0"), "L1"),
        ("constant_offset", M(src, "print(acc)", "print(acc + 1)"), "L1"),
        ("missing_element", M(src, "vals[1:]", "vals[1:-1]"), "L1"),
     ])

src = HDR + ("total = 0\nsign = 1\nfor v in vals:\n"
             "    total = total + sign * v\n    sign = -sign\nprint(total)\n")
task("altsum", "arithmetic", "Soma alternada: primeiro menos o segundo mais o terceiro, etc.",
     src, ["10,1,10,1"], [["5,5,5"], ["7,0,3"]], [
        ("sign_flip", M(src, "sign = 1", "sign = -1"), "L1"),
        ("wrong_operator", M(src, "total + sign * v", "total + v"), "L1"),
        ("off_by_one", M(src, "for v in vals:", "for v in vals[:-1]:"), "L1"),
        ("stale_output", M(src, "    total = total + sign * v\n",
                           "    prev = total\n    total = total + sign * v\n").replace(
                               "print(total)", "print(prev)"), "L1"),
        ("wrong_initial", M(src, "total = 0", "total = 1"), "L1"),
        ("missing_element", M(src, "for v in vals:", "for v in vals[1:]:"), "L1"),
        ("constant_offset", M(src, "print(total)", "print(total + 1)"), "L1"),
     ])

src = ("import sys\n"
       "a = [int(x) for x in sys.argv[1].split(',')]\n"
       "b = [int(x) for x in sys.argv[2].split(',')]\n"
       "total = 0\nfor i in range(len(a)):\n    total = total + a[i] * b[i]\nprint(total)\n")
task("dotprod", "arithmetic", "Produto interno das duas listas, elemento a elemento.",
     src, ["1,2,3", "4,5,6"], [["2,2", "3,3"], ["0,5", "7,1"]], [
        ("swapped_vars", M(src, "a[i] * b[i]", "a[i] * b[len(b) - 1 - i]"), "L1"),
        ("wrong_operator", M(src, "total + a[i] * b[i]", "total * a[i] * b[i]"), "L1"),
        ("off_by_one", M(src, "range(len(a))", "range(len(a) - 1)"), "L1"),
        ("wrong_initial", M(src, "total = 0", "total = 1"), "L1"),
        ("stale_output", M(src, "    total = total + a[i] * b[i]\nprint(total)",
                           "    prev = total\n    total = total + a[i] * b[i]\nprint(prev)"), "L1"),
        ("sign_flip", M(src, "print(total)", "print(-total)"), "L1"),
        ("missing_element", M(src, "range(len(a))", "range(1, len(a))"), "L1"),
     ])

# ----------------------------------------------------------------- contagem
src = HDR + ("count = 0\nfor v in vals:\n    if v >= 10:\n"
             "        count = count + 1\nprint(count)\n")
task("countge", "counting", "Quantos elementos são maiores ou iguais a 10, incluindo repetidos.",
     src, ["5,12,7,20,30"], [["10,10,4"], ["25,1,25"]], [
        ("boundary_condition", M(src, "v >= 10", "v > 10"), "L2"),
        ("wrong_comparison", M(src, "v >= 10", "v <= 10"), "L1"),
        ("off_by_one", M(src, "for v in vals:", "for v in vals[:-1]:"), "L1"),
        ("wrong_initial", M(src, "count = 0", "count = 1"), "L1"),
        ("stale_output", M(src, "        count = count + 1\nprint(count)",
                           "        prev = count\n        count = count + 1\nprint(prev)"), "L1"),
        ("duplicate_handling", M(src, "for v in vals:", "for v in set(vals):"), "L2"),
        ("missing_element", M(src, "for v in vals:", "for v in vals[1:]:"), "L2"),
        ("constant_offset", M(src, "print(count)", "print(count + 1)"), "L1"),
     ])

src = HDR + ("count = 0\nfor v in vals:\n    if v % 2 == 0:\n"
             "        count = count + 1\nprint(count)\n")
task("counteven", "counting", "Quantos elementos são pares (o zero conta como par), incluindo repetidos.",
     src, ["1,2,3,4,5,6,8"], [["2,2,8"], ["0,3,7"]], [
        ("wrong_comparison", M(src, "v % 2 == 0", "v % 2 == 1"), "L1"),
        ("off_by_one", M(src, "for v in vals:", "for v in vals[:-1]:"), "L1"),
        ("wrong_initial", M(src, "count = 0", "count = 1"), "L1"),
        ("stale_output", M(src, "        count = count + 1\nprint(count)",
                           "        prev = count\n        count = count + 1\nprint(prev)"), "L1"),
        ("duplicate_handling", M(src, "for v in vals:", "for v in set(vals):"), "L2"),
        ("missing_element", M(src, "for v in vals:", "for v in vals[1:]:"), "L2"),
        ("constant_offset", M(src, "print(count)", "print(count + 1)"), "L1"),
        ("zero_handling", M(src, "v % 2 == 0", "v % 2 == 0 and v != 0"), "L2"),
     ])

src = HDR + ("count = 0\nfor v in vals:\n    if 10 <= v <= 20:\n"
             "        count = count + 1\nprint(count)\n")
task("rangecount", "counting", "Quantos elementos estão entre 10 e 20, inclusive, incluindo repetidos.",
     src, ["5,15,25,18,30"], [["10,20,1"], ["15,15,2"]], [
        ("boundary_condition", M(src, "10 <= v <= 20", "10 < v < 20"), "L2"),
        ("boundary_condition", M(src, "v <= 20", "v < 20"), "L2"),
        ("wrong_comparison", M(src, "10 <= v <= 20", "v < 10 or v > 20"), "L1"),
        ("wrong_initial", M(src, "count = 0", "count = 1"), "L1"),
        ("constant_offset", M(src, "print(count)", "print(count + 1)"), "L1"),
        ("duplicate_handling", M(src, "for v in vals:", "for v in set(vals):"), "L2"),
        ("missing_element", M(src, "for v in vals:", "for v in vals[1:]:"), "L2"),
     ])

src = HDR_T + ("count = 0\nfor v in vals:\n    if v == target:\n"
               "        count = count + 1\nprint(count)\n")
task("countocc", "searching", "Quantas vezes o alvo ocorre na lista.",
     src, ["2,5,8,3", "2"], [["7,1,7", "7"], ["4,4,4", "9"]], [
        ("duplicate_handling", M(src, "for v in vals:", "for v in set(vals):"), "L2"),
        ("wrong_comparison", M(src, "v == target", "v >= target"), "L1"),
        ("off_by_one", M(src, "for v in vals:", "for v in vals[:-1]:"), "L2"),
        ("wrong_initial", M(src, "count = 0", "count = 1"), "L1"),
        ("stale_output", M(M(src, "count = 0", "count = 0\nprev = 0"),
                           "        count = count + 1\nprint(count)",
                           "        prev = count\n        count = count + 1\nprint(prev)"), "L1"),
        ("constant_offset", M(src, "print(count)", "print(count + 1)"), "L1"),
        ("missing_element", M(src, "for v in vals:", "for v in vals[1:]:"), "L1"),
     ])

# ------------------------------------------------------- ordenação e procura
src = HDR + ("hi = vals[0]\nlo = vals[0]\nfor v in vals[1:]:\n"
             "    if v > hi:\n        hi = v\n    if v < lo:\n        lo = v\nprint(hi - lo)\n")
task("maxdiff", "sorting", "A diferença entre o maior e o menor elemento.",
     src, ["3,9,1,7"], [["5,5,5"], ["-4,0,4"]], [
        ("swapped_vars", M(src, "hi - lo", "lo - hi"), "L1"),
        ("wrong_operator", M(src, "hi - lo", "hi + lo"), "L1"),
        ("off_by_one", M(src, "vals[1:]", "vals[2:]"), "L1"),
        ("wrong_initial", M(src, "lo = vals[0]", "lo = 0"), "L1"),
        ("wrong_aggregation", M(src, "print(hi - lo)", "print(hi)"), "L1"),
        ("missing_element", M(src, "for v in vals[1:]:", "for v in vals[1:-1]:"), "L2"),
        ("sign_flip", M(src, "print(hi - lo)", "print(-(hi - lo))"), "L1"),
     ])

src = HDR + "print(','.join(str(x) for x in sorted(vals)))\n"
task("sortjoin", "sorting", "Os elementos ordenados por ordem crescente, separados por vírgulas.",
     src, ["4,1,3,2"], [["5,5,1"], ["0,-2,7"]], [
        ("wrong_order", M(src, "sorted(vals)", "sorted(vals, reverse=True)"), "L1"),
        ("duplicate_handling", M(src, "sorted(vals)", "sorted(set(vals))"), "L2"),
        ("off_by_one", M(src, "sorted(vals)", "sorted(vals)[:-1]"), "L1"),
        ("wrong_key", M(src, "sorted(vals)", "sorted(vals, key=abs)"), "L2"),
        ("stale_output", M(src, "sorted(vals)", "vals"), "L1"),
        ("missing_element", M(src, "sorted(vals)", "sorted(vals[1:])"), "L1"),
        ("sign_flip", M(src, "str(x)", "str(-x)"), "L1"),
     ])

src = HDR + "s = sorted(vals)\nn = len(s)\nprint(s[n // 2])\n"
task("median", "sorting",
     "O elemento do meio depois de ordenar (o do meio superior, se a contagem for par).",
     src, ["5,1,3"], [["4,1,3,2"], ["9,9,1"]], [
        ("median_rule", M(src, "s[n // 2]", "s[(n - 1) // 2]"), "L2"),
        ("wrong_order", M(src, "s[n // 2]", "vals[n // 2]"), "L1"),
        ("off_by_one", M(src, "s[n // 2]", "s[n // 2 + 1]"), "L1"),
        ("wrong_aggregation", M(src, "print(s[n // 2])", "print(s[-1])"), "L1"),
        ("stale_output", M(src, "print(s[n // 2])", "print(s[0])"), "L1"),
        ("wrong_aggregation", M(src, "print(s[n // 2])", "print(sum(vals) // len(vals))"), "L2"),
     ])

src = HDR + "s = sorted(vals)\nprint(s[-2])\n"
task("secondmax", "sorting", "O segundo maior elemento (repetidos contam).",
     src, ["1,9,4"], [["9,9,1"], ["3,3,3,1"]], [
        ("duplicate_handling", M(src, "sorted(vals)", "sorted(set(vals))"), "L2"),
        ("off_by_one", M(src, "s[-2]", "s[-3]"), "L1"),
        ("wrong_aggregation", M(src, "print(s[-2])", "print(s[-1])"), "L1"),
        ("stale_output", M(src, "print(s[-2])", "print(s[0])"), "L1"),
        ("sign_flip", M(src, "print(s[-2])", "print(-s[-2])"), "L1"),
        ("missing_element", M(src, "sorted(vals)", "sorted(vals[1:])"), "L2"),
     ])

src = HDR_T + ("idx = -1\nfor i, v in enumerate(vals):\n"
               "    if v == target:\n        idx = i\n        break\nprint(idx)\n")
task("firstindex", "searching",
     "A posição (a começar em 0) da primeira ocorrência do alvo, ou -1 se não ocorrer.",
     src, ["4,7,2,9", "7"], [["5,5,5", "5"], ["1,2,3", "8"]], [
        ("tie_break", M(src, "        idx = i\n        break", "        idx = i"), "L2"),
        ("off_by_one", M(src, "idx = i", "idx = i + 1"), "L1"),
        ("wrong_comparison", M(src, "v == target", "v > target"), "L1"),
        ("sentinel_value", M(src, "idx = -1", "idx = 0"), "L2"),
        ("stale_output", M(src, "print(idx)", "print(i)"), "L2"),
        ("missing_element", M(src, "enumerate(vals)", "enumerate(vals[1:])"), "L1"),
     ])

# ------------------------------------------------------------------ médias
src = HDR + ("total = 0\nfor v in vals:\n    total = total + v\n"
             "print(f'{total / len(vals):.2f}')\n")
task("average", "arithmetic", "A média aritmética dos elementos, com duas casas decimais, incluindo repetidos.",
     src, ["2,4,6"], [["1,2"], ["3,3,6"]], [
        ("truncation", M(src, "total / len(vals)", "total // len(vals)"), "L2"),
        ("wrong_operator", M(src, "total + v", "total * v"), "L1"),
        ("off_by_one", M(src, "len(vals)", "len(vals) - 1"), "L1"),
        ("wrong_initial", M(src, "total = 0", "total = 3"), "L1"),
        ("stale_output", M(src, "print(f'{total / len(vals):.2f}')",
                           "print(f'{vals[0]:.2f}')"), "L1"),
        ("sign_flip", M(src, "total / len(vals)", "-(total / len(vals))"), "L1"),
        ("duplicate_handling", M(src, "for v in vals:", "for v in set(vals):"), "L2"),
     ])

# ------------------------------------------------------------------ cadeias
src = ("import sys\ns = sys.argv[1]\ncount = 0\nfor ch in s:\n"
       "    if ch in 'aeiouAEIOU':\n        count = count + 1\nprint(count)\n")
task("vowels", "strings", "Quantas vogais tem a cadeia, maiúsculas ou minúsculas.",
     src, ["abacaxi"], [["AEIOU"], ["xyz"]], [
        ("case_handling", M(src, "'aeiouAEIOU'", "'aeiou'"), "L2"),
        ("wrong_comparison", M(src, "ch in 'aeiouAEIOU'", "ch not in 'aeiouAEIOU'"), "L1"),
        ("off_by_one", M(src, "for ch in s:", "for ch in s[:-1]:"), "L1"),
        ("wrong_initial", M(src, "count = 0", "count = 1"), "L1"),
        ("stale_output", M(M(src, "count = 0", "count = 0\nprev = 0"),
                           "        count = count + 1\nprint(count)",
                           "        prev = count\n        count = count + 1\nprint(prev)"), "L1"),
        ("missing_element", M(src, "for ch in s:", "for ch in s[1:]:"), "L1"),
     ])

src = "import sys\ns = sys.argv[1]\nprint(s[::-1])\n"
task("reverse", "strings", "A cadeia invertida.",
     src, ["casa"], [["sol"], ["lua"]], [
        ("stale_output", M(src, "print(s[::-1])", "print(s)"), "L1"),
        ("wrong_operator", M(src, "s[::-1]", "s.upper()[::-1]"), "L1"),
        ("off_by_one", M(src, "s[::-1]", "s[-2::-1]"), "L1"),
        ("missing_element", M(src, "s[::-1]", "s[::-1][1:]"), "L1"),
        ("wrong_order", M(src, "print(s[::-1])", "print(''.join(sorted(s)))"), "L1"),
     ])

src = "import sys\ns = sys.argv[1]\nprint(len(s.split()))\n"
task("wordcount", "strings", "Quantas palavras tem a cadeia (espaços repetidos contam como um separador).",
     src, ["o ceu esta azul"], [["um  dois"], ["palavra"]], [
        ("whitespace_handling", M(src, "s.split()", "s.split(' ')"), "L2"),
        ("stale_output", M(src, "print(len(s.split()))", "print(len(s))"), "L1"),
        ("off_by_one", M(src, "s.split()", "s.split()[:-1]"), "L1"),
        ("constant_offset", M(src, "print(len(s.split()))", "print(len(s.split()) + 1)"), "L1"),
        ("wrong_operator", M(src, "print(len(s.split()))",
                             "print(sum(len(w) for w in s.split()))"), "L1"),
     ])

src = ("import sys\ns = sys.argv[1]\nt = s.lower()\n"
       "print('yes' if t == t[::-1] else 'no')\n")
task("palindrome", "strings", "Se a cadeia é um palíndromo, ignorando maiúsculas/minúsculas.",
     src, ["radar"], [["Level"], ["casa"]], [
        ("case_handling", M(src, "t = s.lower()", "t = s"), "L2"),
        ("wrong_operator", M(src, "t == t[::-1]", "t != t[::-1]"), "L1"),
        ("constant_output", M(src, "print('yes' if t == t[::-1] else 'no')",
                              "print('yes')"), "L2"),
        ("off_by_one", M(src, "t == t[::-1]", "t[:-1] == t[:-1][::-1]"), "L1"),
        ("stale_output", M(src, "print('yes' if t == t[::-1] else 'no')",
                           "print(t)"), "L1"),
     ])

src = ("import sys\nwords = sys.argv[1].split()\nbest = 0\nfor w in words:\n"
       "    if len(w) > best:\n        best = len(w)\nprint(best)\n")
task("longestword", "strings", "O comprimento da palavra mais longa.",
     src, ["o sol brilha"], [["aa  bb"], ["x yy zzz"], ["a b"]], [
        ("wrong_comparison", M(src, "len(w) > best", "len(w) < best"), "L1"),
        ("stale_output", M(src, "        best = len(w)\nprint(best)",
                           "        prev = best\n        best = len(w)\nprint(prev)"), "L1"),
        ("off_by_one", M(src, "len(w) > best", "len(w) - 1 > best"), "L2"),
        ("wrong_initial", M(src, "best = 0", "best = 2"), "L2"),
        ("constant_offset", M(src, "print(best)", "print(best + 1)"), "L1"),
        ("wrong_aggregation", M(src, "print(best)", "print(len(words[0]))"), "L1"),
     ])


# --------------------------------------------------------------- validação
def run_source(source, args):
    tmp = tempfile.mkdtemp(prefix="reverify-gen-")
    try:
        with open(os.path.join(tmp, "program.py"), "w") as f:
            f.write(source)
        code, out, err, _ = reverify.run_command(
            [sys.executable, "program.py"] + list(args), cwd=tmp)
        return code, out, err
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    cases = []
    errors = []
    for t in TASKS:
        all_args = [t["recorded_args"]] + t["property_args"]
        correct_out = []
        for args in all_args:
            code, out, err = run_source(t["correct"], args)
            if code != 0:
                errors.append(f"{t['id']}: programa correto falhou em {args}: {err}")
                break
            correct_out.append(out)
        else:
            for i, (klass, defect_src, channel) in enumerate(t["mutants"], 1):
                defect_out = []
                ok = True
                for args in all_args:
                    code, out, err = run_source(defect_src, args)
                    if code != 0:
                        errors.append(
                            f"{t['id']} mutante {i} ({klass}): defeituoso falhou "
                            f"em {args}: {err.strip()[:200]}")
                        ok = False
                        break
                    defect_out.append(out)
                if not ok:
                    continue
                if defect_out[0] != correct_out[0]:
                    actual = "L1"
                elif any(d != c for d, c in zip(defect_out[1:], correct_out[1:])):
                    actual = "L2"
                else:
                    errors.append(
                        f"{t['id']} mutante {i} ({klass}): defeito não difere "
                        "em nenhuma entrada — caso inútil")
                    continue
                if actual != channel:
                    errors.append(
                        f"{t['id']} mutante {i} ({klass}): canal declarado "
                        f"{channel}, calculado {actual}")
                    continue
                cases.append({
                    "id": f"{t['id']}-{i:02d}",
                    "task": t["id"],
                    "family": t["family"],
                    "class": klass,
                    "channel": channel,
                    "claim": t["claim"],
                    "correct_src": t["correct"],
                    "defect_src": defect_src,
                    "recorded_args": t["recorded_args"],
                    "property_args": t["property_args"],
                    "recorded_expected": correct_out[0],
                    "property_expected": correct_out[1:],
                })
    if errors:
        print("ERROS DE GERAÇÃO:", file=sys.stderr)
        for e in errors:
            print(" -", e, file=sys.stderr)
        return 1
    random.Random(SEED).shuffle(cases)
    payload = {
        "seed": SEED,
        "generator": "generate_cases.py (mutações sistemáticas validadas por execução)",
        "total_defects": len(cases),
        "cases": cases,
    }
    with open(os.path.join(HERE, "cases_expanded.json"), "w") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")
    l2 = sum(1 for c in cases if c["channel"] == "L2")
    print(f"OK: {len(cases)} defeitos gerados e validados "
          f"({len(cases) - l2} canal L1, {l2} canal L2) a partir de "
          f"{len(TASKS)} tarefas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
