#!/usr/bin/env python3
"""Corre o banco de defeitos completo do ReVerify (Fase 2) e publica as
taxas medidas em results.json e RESULTS.md.

Banco = mini-banco v1 (cases.py: 12 defeitos em 5 classes, deteção por
reprodução) + banco expandido (cases_expanded.json, gerado por
generate_cases.py: defeitos por mutação sistemática validados por
execução, incluindo defeitos que não alteram a saída no caso registado e
só as propriedades declaradas no certificado — nível L2 — apanham).

Para cada caso: o certificado é construído a partir da afirmação (saída
esperada do programa correto no caso registado + propriedades declaradas
com os resultados esperados nas outras entradas). Verifica-se
(a) o programa com defeito — deteção = a verificação falhar — e
(b) o programa correto como controlo limpo — falso positivo = a
verificação falhar.

O canal de deteção de cada defeito apanhado é classificado a partir do
relatório da própria corrida: L1 se a saída reproduzida no caso registado
diferiu da esperada; L2 se reproduziu exatamente mas uma propriedade
declarada falhou.

Uso: python3 score_benchmark.py
Só biblioteca padrão. Reutiliza o núcleo de ../code/reverify.py.
"""

import importlib.util
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL_PATH = os.path.join(HERE, "..", "code", "reverify.py")

spec = importlib.util.spec_from_file_location("reverify", TOOL_PATH)
reverify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reverify)

sys.path.insert(0, HERE)
from cases import CASES as CASES_V1  # noqa: E402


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
    tmp = tempfile.mkdtemp(prefix="reverify-bench-")
    try:
        with open(os.path.join(tmp, "program.py"), "w") as f:
            f.write(source_code)
        cert = make_cert(tmp, case)
        return reverify.verify_certificate(cert, tmp)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def run_expected(source_code, args):
    tmp = tempfile.mkdtemp(prefix="reverify-bench-exp-")
    try:
        with open(os.path.join(tmp, "program.py"), "w") as f:
            f.write(source_code)
        code, out, err, _ = reverify.run_command(
            [sys.executable, "program.py"] + list(args), cwd=tmp)
        assert code == 0, f"programa correto falhou: {err}"
        return out
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def load_cases():
    cases = []
    # v1: sem argumentos nem propriedades; a "entrada registada" é o próprio
    # programa sem argumentos e o esperado é medido do programa correto.
    for case_id, klass, correct_src, defect_src in CASES_V1:
        expected = run_expected(correct_src, [])
        cases.append({
            "id": case_id, "phase": "v1", "task": case_id, "family": "v1",
            "class": klass, "channel": "L1",
            "claim": f"mini-banco v1, caso {case_id}",
            "correct_src": correct_src, "defect_src": defect_src,
            "recorded_args": [], "property_args": [], "property_expected": [],
            "recorded_expected": expected,
        })
    with open(os.path.join(HERE, "cases_expanded.json")) as f:
        expanded = json.load(f)
    for c in expanded["cases"]:
        c = dict(c)
        c["phase"] = "expandido"
        cases.append(c)
    return cases


def main():
    started = time.time()
    cases = load_cases()
    per_class = {}
    per_channel = {"L1": {"defects": 0, "detected": 0},
                   "L2": {"defects": 0, "detected": 0}}
    rows = []
    failures = []
    total_defects = detected = 0
    total_controls = false_positives = 0

    for case in cases:
        dres = verify_source(case["defect_src"], case)
        cres = verify_source(case["correct_src"], case)
        was_detected = not dres["passed"]
        was_fp = not cres["passed"]
        actual_channel = None
        if was_detected:
            reproduced = (dres.get("run") or {}).get("stdout")
            actual_channel = ("L1" if reproduced != case["recorded_expected"]
                              else "L2")
        reason = None
        if not was_detected:
            reason = ("reproduziu a saída registada e passou em todas as "
                      "propriedades declaradas; falhas registadas: "
                      + ("; ".join(dres["failures"]) or "nenhuma"))
            failures.append({"case": case["id"], "class": case["class"],
                             "channel_declared": case["channel"],
                             "reason": reason})
        total_defects += 1
        detected += was_detected
        total_controls += 1
        false_positives += was_fp
        c = per_class.setdefault(case["class"],
                                 {"defects": 0, "detected": 0,
                                  "controls": 0, "false_positives": 0})
        c["defects"] += 1
        c["detected"] += was_detected
        c["controls"] += 1
        c["false_positives"] += was_fp
        ch = per_channel[case["channel"]]
        ch["defects"] += 1
        ch["detected"] += was_detected
        rows.append({
            "case": case["id"], "phase": case["phase"],
            "task": case["task"], "family": case["family"],
            "class": case["class"],
            "channel_declared": case["channel"],
            "channel_actual": actual_channel,
            "defect_detected": was_detected,
            "defect_level": dres["verdict_level"],
            "control_false_positive": was_fp,
            "control_level": cres["verdict_level"],
            "reason_if_missed": reason,
        })

    elapsed = round(time.time() - started, 3)
    summary = {
        "tool": "ReVerify (Fase 2)",
        "total_defects": total_defects,
        "detected": detected,
        "detection_rate": detected / total_defects if total_defects else None,
        "total_controls": total_controls,
        "false_positives": false_positives,
        "false_positive_rate": (false_positives / total_controls
                                if total_controls else None),
        "per_class": per_class,
        "per_channel": per_channel,
        "missed": failures,
        "cases": rows,
        "elapsed_seconds": elapsed,
        "tool_versions": reverify.tool_versions(),
    }
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
        f.write("\n")

    lines = ["# Banco de defeitos — resultados medidos (Fase 2)", ""]
    lines.append(f"Corrida completa em {elapsed}s. Ferramenta: ReVerify "
                 f"(Fase 2), Python {summary['tool_versions']['python']}. "
                 "Banco: mini-banco v1 (12 defeitos) + banco expandido "
                 "gerado por mutações sistemáticas validadas por execução "
                 "(`generate_cases.py`, semente fixa), cada defeito com o "
                 "programa correto correspondente como controlo limpo.")
    lines.append("")
    lines.append(f"- Defeitos inseridos: {total_defects}; detetados: {detected} "
                 f"(**taxa de deteção {summary['detection_rate']:.1%}**)")
    lines.append(f"- Controlos limpos: {total_controls}; falsos positivos: "
                 f"{false_positives} (**taxa de falsos positivos "
                 f"{summary['false_positive_rate']:.1%}**)")
    l1, l2 = per_channel["L1"], per_channel["L2"]
    lines.append(f"- Canal L1 (a reprodução simples apanha): {l1['detected']}/"
                 f"{l1['defects']} detetados")
    lines.append(f"- Canal L2 (só as propriedades declaradas apanham; a "
                 f"reprodução simples não apanha): {l2['detected']}/"
                 f"{l2['defects']} detetados")
    lines.append("")
    lines.append("## Por classe de defeito")
    lines.append("")
    lines.append("| Classe | Defeitos | Detetados | Taxa | Falsos positivos |")
    lines.append("|---|---|---|---|---|")
    for klass, c in sorted(per_class.items()):
        rate = c["detected"] / c["defects"] if c["defects"] else 0
        lines.append(f"| {klass} | {c['defects']} | {c['detected']} | "
                     f"{rate:.0%} | {c['false_positives']}/{c['controls']} |")
    lines.append("")
    lines.append("## Defeitos NÃO apanhados (todos, com a razão provável)")
    lines.append("")
    if failures:
        for f_ in failures:
            lines.append(f"- {f_['case']} ({f_['class']}, canal declarado "
                         f"{f_['channel_declared']}): {f_['reason']}")
    else:
        lines.append("- Nenhum: todos os defeitos do banco foram apanhados "
                     "nesta corrida. Ver a leitura honesta abaixo antes de "
                     "citar este número.")
    lines.append("")
    lines.append("## Caso a caso")
    lines.append("")
    for r in rows:
        det = ("detetado" if r["defect_detected"]
               else "**NÃO detetado**")
        canal = (f", canal {r['channel_actual']}" if r["channel_actual"]
                 else "")
        fp = ("**falso positivo**" if r["control_false_positive"]
              else "controlo ok")
        lines.append(f"- {r['case']} ({r['class']}, {r['phase']}): defeito "
                     f"{det}{canal}; {fp}")
    lines.append("")
    lines.append("## Leitura honesta destes números")
    lines.append("")
    lines.append("O banco foi gerado por mutações do nosso próprio código e "
                 "cada caso foi validado por execução antes de entrar: um "
                 "defeito só entra se diferir do correto na entrada "
                 "registada ou em pelo menos uma entrada de propriedade. "
                 "Por construção, portanto, a taxa de deteção mede se o "
                 "mecanismo de verificação (reprodução + propriedades "
                 "declaradas) funciona de ponta a ponta e classifica bem o "
                 "canal — não mede a taxa que se deve esperar em código "
                 "real de terceiros, onde os defeitos não foram desenhados "
                 "para serem apanháveis pelas propriedades declaradas. Os "
                 "alvos da proposta (≥80% nas classes cobertas, ≤5% de "
                 "falsos positivos) só serão testes a sério com defeitos "
                 "externos e código que não escrevemos. O que esta fase "
                 "prova: o canal L2 existe e apanha defeitos que a "
                 "reprodução simples confirma como bons; o que ainda não "
                 "prova: generalização para defeitos não antecipados.")
    lines.append("")
    lines.append("Números reproduzíveis correndo `python3 generate_cases.py` "
                 "(regenera o banco) e `python3 score_benchmark.py`.")
    lines.append("")
    with open(os.path.join(HERE, "RESULTS.md"), "w") as f:
        f.write("\n".join(lines))

    print(json.dumps({k: summary[k] for k in
                      ("total_defects", "detected", "detection_rate",
                       "total_controls", "false_positives",
                       "false_positive_rate", "elapsed_seconds")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
