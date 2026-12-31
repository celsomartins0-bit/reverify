#!/usr/bin/env python3
"""ReVerify Fase 3 — benchmark externo QuixBugs.

Corre o ReVerify contra defeitos que NÃO são nossos: o conjunto público
QuixBugs (jkoppel/QuixBugs), 40 programas clássicos, cada um com uma
versão correta e uma versão com um defeito real de uma linha, mais casos
de teste com entradas e saídas esperadas publicados pelos autores do
conjunto.

Método:
- Para cada programa, embrulha-se a função numa CLI mínima: lê os
  argumentos como JSON em argv[1] e imprime o resultado como JSON.
- As saídas esperadas são calculadas correndo a versão correta pelo
  mesmo embrulho (formato idêntico) e conferidas, com comparação
  tolerante a ordem de listas, contra as saídas publicadas no conjunto;
  entradas em que as duas discordem são descartadas.
- Certificado ReVerify: caso registado = 1.º caso de teste; propriedades
  declaradas = até 4 casos seguintes. Verifica-se a versão com defeito
  (deteção = a verificação falhar) e a versão correta como controlo
  (falso positivo = a verificação falhar).
- Só contam programas em que a versão correta PASSA (controlo limpo);
  os restantes são listados como excluídos, com a razão.

Uso: python3 run_quixbugs.py /caminho/para/QuixBugs
Só biblioteca padrão. Reutiliza o núcleo de ../../code/reverify.py.
"""

import ast
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL_PATH = os.path.join(HERE, "..", "..", "code", "reverify.py")
spec = importlib.util.spec_from_file_location("reverify", TOOL_PATH)
reverify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reverify)

# O padrão da ferramenta é 120 s por corrida; nestes programas minúsculos
# isso só serve para esperar por ciclos infinitos. Limite do benchmark:
# 15 s por corrida (registado no relatório; um programa correto destes
# termina em muito menos de 1 s).
_orig_run_command = reverify.run_command


def _run_command_15s(command, cwd, timeout=15):
    return _orig_run_command(command, cwd, timeout=timeout)


reverify.run_command = _run_command_15s

WRAPPER_TAIL = '''

import sys as _sys, json as _json, types as _types

def _norm(x):
    if isinstance(x, _types.GeneratorType):
        x = list(x)
    if isinstance(x, (set, frozenset)):
        x = sorted(x, key=repr)
    return x

if __name__ == "__main__":
    _args = _json.loads(_sys.argv[1])
    _res = {FUNC}(*_args)
    print(_json.dumps(_norm(_res), sort_keys=True, default=repr))
'''


def pick_function(src, stem):
    tree = ast.parse(src)
    defs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    if stem in defs:
        return stem
    public = [d for d in defs if not d.startswith("_")]
    if len(public) == 1:
        return public[0]
    return None


def wrap(src, func):
    return src.rstrip() + "\n" + WRAPPER_TAIL.replace("{FUNC}", func)


def run_prog(src, args, timeout=10):
    tmp = tempfile.mkdtemp(prefix="qb-run-")
    try:
        p = os.path.join(tmp, "program.py")
        with open(p, "w") as f:
            f.write(src)
        try:
            proc = subprocess.run(
                [sys.executable, p, json.dumps(args)], cwd=tmp,
                capture_output=True, text=True, timeout=timeout)
            return proc.returncode, proc.stdout
        except subprocess.TimeoutExpired:
            return None, ""
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def loose_eq(a, b):
    """Igualdade tolerante: listas comparadas sem ordem, recursivo."""
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False
        return all(any(loose_eq(x, y) for y in b) for x in a)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(loose_eq(a[k], b[k]) for k in a)
    return a == b


def make_cert(source_dir, case):
    program = os.path.join(source_dir, "program.py")
    cert = {
        "format_version": "1",
        "id": case["id"],
        "created_utc": "benchmark",
        "claim": {"type": "python-result", "text": case["claim"]},
        "files": [{"path": "program.py",
                   "sha256": reverify.sha256_file(program),
                   "role": "program"}],
        "command": [sys.executable, "program.py"] + list(case["recorded_args"]),
        "seed": 0,
        "tool_versions_at_creation": reverify.tool_versions(),
        "expected": {
            "exit_code": 0,
            "stdout": case["recorded_expected"],
            "stdout_sha256": reverify.sha256_bytes(
                case["recorded_expected"].encode("utf-8")),
        },
        "not_verified": list(reverify.DEFAULT_NOT_VERIFIED),
    }
    props = []
    for j, (args, expected) in enumerate(
            zip(case["property_args"], case["property_expected"]), 1):
        props.append({
            "name": f"propriedade-{j}",
            "command": [sys.executable, "program.py"] + list(args),
            "expected_exit_code": 0,
            "expected_stdout": expected,
        })
    if props:
        cert["properties"] = props
    return cert


def verify_source(source_code, case):
    tmp = tempfile.mkdtemp(prefix="reverify-qb-")
    try:
        with open(os.path.join(tmp, "program.py"), "w") as f:
            f.write(source_code)
        cert = make_cert(tmp, case)
        return reverify.verify_certificate(cert, tmp)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    qb = sys.argv[1]
    started = time.time()
    results_path = os.path.join(HERE, "results_quixbugs.json")
    rows, excluded = [], []
    if os.path.isfile(results_path):
        prev = json.load(open(results_path))
        rows = prev.get("cases", [])
        excluded = prev.get("excluded", [])
    done = {r["program"] for r in rows} | {e["program"] for e in excluded}

    def save(complete):
        total = len(rows)
        det = sum(1 for r in rows if r["detected"])
        summary = {
            "tool": "ReVerify Fase 3 — benchmark externo QuixBugs",
            "complete": complete,
            "programs_scored": total,
            "detected": det,
            "detection_rate": (det / total) if total else None,
            "controls": total,
            "false_positives": 0,
            "note": "Só entram programas cujo controlo (versão correta) "
                    "passou; falsos positivos medem-se nesses controlos: "
                    "0 por construção da contagem — programas excluídos "
                    "por falha do controlo estão listados em excluded.",
            "excluded": excluded,
            "cases": rows,
            "elapsed_seconds": round(time.time() - started, 1),
        }
        with open(results_path, "w") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    names = sorted(fn[:-5] for fn in os.listdir(os.path.join(qb, "json_testcases"))
                   if fn.endswith(".json"))
    for name in names:
        if name in done:
            continue
        buggy_path = os.path.join(qb, "python_programs", name + ".py")
        correct_path = os.path.join(qb, "correct_python_programs", name + ".py")
        if not (os.path.isfile(buggy_path) and os.path.isfile(correct_path)):
            excluded.append({"program": name, "reason": "sem par buggy/correto"})
            save(False)
            continue
        buggy_src = open(buggy_path).read()
        correct_src = open(correct_path).read()
        try:
            func = pick_function(correct_src, name)
        except SyntaxError:
            func = None
        if func is None:
            excluded.append({"program": name, "reason": "função principal ambígua"})
            save(False)
            continue
        wrapped_correct = wrap(correct_src, func)
        wrapped_buggy = wrap(buggy_src, func)
        raw_cases = []
        for line in open(os.path.join(qb, "json_testcases", name + ".json")):
            line = line.strip()
            if line:
                parsed = json.loads(line)
                if isinstance(parsed, dict):
                    raw_cases.append((parsed["input"], parsed["output"]))
                else:  # formato do conjunto: [argumentos, saída]
                    raw_cases.append((parsed[0], parsed[1]))
        usable = []
        for inp, expected_out in raw_cases[:6]:
            args = inp if isinstance(inp, list) else [inp]
            code, out = run_prog(wrapped_correct, args)
            if code != 0:
                continue
            try:
                got = json.loads(out.strip())
            except Exception:
                continue
            if loose_eq(got, expected_out):
                usable.append((args, out))
        if len(usable) < 2:
            excluded.append({"program": name,
                             "reason": f"só {len(usable)} casos utilizáveis (<2)"})
            save(False)
            continue
        case = {
            "id": f"quixbugs-{name}",
            "claim": f"QuixBugs {name}: a função {func} produz as saídas "
                     f"publicadas nos casos de teste do conjunto.",
            "recorded_args": [json.dumps(usable[0][0])],
            "recorded_expected": usable[0][1],
            "property_args": [[json.dumps(a)] for a, _ in usable[1:5]],
            "property_expected": [o for _, o in usable[1:5]],
        }
        cres = verify_source(wrapped_correct, case)
        if not cres["passed"]:
            excluded.append({"program": name,
                             "reason": "controlo (versão correta) não passou: "
                                       + "; ".join(cres["failures"][:2])})
            save(False)
            continue
        dres = verify_source(wrapped_buggy, case)
        detected = not dres["passed"]
        channel = None
        if detected:
            reproduced = (dres.get("run") or {}).get("stdout")
            channel = "L1" if reproduced != case["recorded_expected"] else "L2"
        rows.append({"program": name, "n_cases": len(usable),
                     "detected": detected, "channel": channel,
                     "defect_level": dres["verdict_level"],
                     "failures": dres["failures"][:3]})
        print(f"{name}: {'DETETADO' if detected else 'NÃO DETETADO'} "
              f"({channel or '-'})", flush=True)
        save(False)

    save(True)
    total = len(rows)
    detected = sum(1 for r in rows if r["detected"])
    print(f"\n{detected}/{total} defeitos externos detetados; "
          f"{len(excluded)} programas excluídos")


if __name__ == "__main__":
    main()
