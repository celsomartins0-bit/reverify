#!/usr/bin/env python3
"""ReVerify v0 — independent checking for AI-generated research code and proofs.

Single-file command-line tool, Python standard library only.

Design rule (the whole point of the project): whoever generated an artefact
must not be the one who checks it. `create` records a claim and the expected
outcome on the generator's side. `verify` is a separate, small path: it copies
the files named in the certificate into a clean temporary directory, re-runs
the recorded command with a minimal environment, and compares the outcome
with the certificate. It never imports the submitted code.

Verdict levels (never displayed higher than the evidence supports):
  L0  not checked / check failed
  L1  reproduced on a clean machine (output and exit code match)
  L2  L1 plus independent property checks passed — either a checker file
      written from the claim, or properties declared in the certificate
      (extra invocations with claim-derived expected outcomes, executed by
      the verifier itself; added in Phase 2)
  L3  proof checked by a trusted kernel, axioms listed (Lean path;
      implemented in Phase 2 — see ../lean/DESIGN.md)

Usage:
  python3 reverify.py create  --source DIR --out CERT.json --id ID \
      --claim-text "..." --command "python3 program.py" \
      [--checker checker.py] [--seed 42] [--not-verified "..."] ...
  python3 reverify.py verify  --source DIR --cert CERT.json --report REPORT.md
      (exit code 0 if the verdict is a pass at L1 or above, 1 otherwise)
"""

import argparse
import glob
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

FORMAT_VERSION = "1"

LEVEL_DEFS = {
    "L0": "Not checked, or the check failed. No reliance should be placed on the claim.",
    "L1": "Reproduced on a clean machine: files match their recorded hashes, the recorded command was re-run in a clean environment, and exit code and output match the certificate.",
    "L2": "L1, plus independent property checks written from the claim statement (not from the implementation) were run and passed.",
    "L3": "Proof checked by a trusted kernel (e.g. the Lean kernel), with the axioms actually used listed in the report and compared against the axioms the certificate allows.",
}

DEFAULT_NOT_VERIFIED = [
    "Whether the claim itself is the right claim to make (correct statement, correct specification) was not reviewed.",
    "Whether the code or proof is fit for any particular purpose was not assessed.",
    "Inputs other than the ones recorded in the certificate were not tested, except where independent property checks are listed.",
    "The honesty of the certificate's recorded expected outcome is not established by verification; verification establishes that the recorded files reproduce it.",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_env() -> dict:
    """Minimal environment for a verification run: no inherited variables
    except a bare PATH and locale, so results cannot silently depend on the
    generator's shell state."""
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "REVERIFY_CLEAN_ENV": "1",
        "PYTHONHASHSEED": "0",
    }


def run_command(command, cwd, timeout=120):
    """Run a command (list form) in cwd with the clean environment.
    Returns (exit_code, stdout, stderr, elapsed_seconds)."""
    start = time.time()
    try:
        proc = subprocess.run(
            command, cwd=cwd, env=clean_env(), capture_output=True,
            text=True, timeout=timeout,
        )
        return proc.returncode, proc.stdout, proc.stderr, time.time() - start
    except subprocess.TimeoutExpired:
        return None, "", f"TIMEOUT after {timeout}s", time.time() - start


def tool_versions() -> dict:
    return {
        "python": platform.python_version(),
        "reverify": "0.1.0",
        "platform": platform.platform(),
    }


# ---------------------------------------------------------------- create ----

def cmd_create(args) -> int:
    source = os.path.abspath(args.source)
    if not os.path.isdir(source):
        print(f"error: source directory not found: {source}", file=sys.stderr)
        return 2
    command = shlex.split(args.command)
    files = []
    for name in sorted(os.listdir(source)):
        path = os.path.join(source, name)
        if os.path.isfile(path):
            role = "program"
            if args.checker and name == args.checker:
                role = "checker"
            elif name.endswith(".lean"):
                role = "proof"
            files.append({"path": name, "sha256": sha256_file(path), "role": role})
    if not files:
        print("error: no files in source directory", file=sys.stderr)
        return 2

    # Generator-side run: capture the expected outcome once, in the source dir.
    code, out, err, elapsed = run_command(command, cwd=source)
    cert = {
        "format_version": FORMAT_VERSION,
        "id": args.id,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "claim": {
            "type": args.claim_type,
            "text": args.claim_text,
        },
        "files": files,
        "command": command,
        "seed": args.seed,
        "tool_versions_at_creation": tool_versions(),
        "expected": {
            "exit_code": code,
            "stdout": out,
            "stdout_sha256": sha256_bytes(out.encode("utf-8")),
        },
        "not_verified": list(DEFAULT_NOT_VERIFIED) + list(args.not_verified or []),
    }
    if args.checker:
        cert["checker_command"] = [sys.executable, args.checker]
    if getattr(args, "properties_json", None):
        with open(args.properties_json, encoding="utf-8") as f:
            cert["properties"] = json.load(f)
    if args.claim_type == "lean-proof":
        lean_file = getattr(args, "lean_file", None)
        if not lean_file:
            lean_names = [fn["path"] for fn in files
                          if fn["path"].endswith(".lean")]
            lean_file = lean_names[0] if lean_names else None
        cert["lean"] = {
            "file": lean_file,
            "theorem": getattr(args, "theorem", None),
            "allowed_axioms": [a.strip() for a in
                               (getattr(args, "allowed_axioms", "") or "")
                               .split(",") if a.strip()],
        }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(cert, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"certificate written: {args.out}")
    print(f"generator-side run: exit_code={code} in {elapsed:.3f}s, "
          f"stdout_sha256={cert['expected']['stdout_sha256']}")
    return 0


# ---------------------------------------------------------------- verify ----

def find_lean_binary(cert: dict) -> str | None:
    """Locate a Lean binary: certificate pin, environment, PATH, elan home,
    or the locally installed toolchain under the workspace. Returns None if
    no Lean toolchain is available."""
    cfg = cert.get("lean", {}) or {}
    candidates = []
    if cfg.get("binary"):
        candidates.append(cfg["binary"])
    if os.environ.get("REVERIFY_LEAN_BIN"):
        candidates.append(os.environ["REVERIFY_LEAN_BIN"])
    on_path = shutil.which("lean")
    if on_path:
        candidates.append(on_path)
    candidates.append(os.path.expanduser("~/.elan/bin/lean"))
    candidates.extend(sorted(glob.glob(os.path.expanduser(
        "~/workspace/goals/*/hidden_files/lean/elan-home/toolchains/*/bin/lean"))))
    for cand in candidates:
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def verify_lean(cert: dict, source: str, result: dict) -> dict:
    """Lean checker path (Phase 2, minimal functional version).

    Copies the proof files into a clean directory, recompiles them with the
    Lean binary (the trusted kernel decides), then compiles an audit copy
    with `#print axioms <theorem>` appended and compares the axioms actually
    used against the certificate's allowed list. L3 is issued only when the
    recompilation is accepted and every axiom used is allowed."""
    cfg = cert.get("lean", {}) or {}
    theorem = cfg.get("theorem")
    allowed = list(cfg.get("allowed_axioms", []))
    lean_file = cfg.get("file")
    if not lean_file:
        names = [e["path"] for e in cert["files"] if e["path"].endswith(".lean")]
        lean_file = names[0] if names else None
    result["lean"] = {"theorem": theorem, "allowed_axioms": allowed,
                      "file": lean_file}
    if result["failures"]:
        result["verdict_level"] = "L0"
        result["passed"] = False
        return result
    if not lean_file or not theorem:
        result["failures"].append(
            "lean-proof certificate lacks lean.file or lean.theorem")
        result["verdict_level"] = "L0"
        result["passed"] = False
        return result
    binary = find_lean_binary(cert)
    if not binary:
        result["failures"].append(
            "no Lean toolchain found locally; lean-proof claim cannot be checked")
        result["verdict_level"] = "L0"
        result["passed"] = False
        return result
    vcode, vout, verr, _ = run_command([binary, "--version"], cwd=source)
    version = (vout or verr).strip()
    result["lean"]["binary"] = binary
    result["lean"]["version"] = version
    result["steps"].append(f"lean toolchain: {version} ({binary})")

    tmp = tempfile.mkdtemp(prefix="reverify-lean-")
    try:
        for entry in cert["files"]:
            shutil.copy2(os.path.join(source, entry["path"]),
                         os.path.join(tmp, entry["path"]))
        proof_path = os.path.join(tmp, lean_file)
        with open(proof_path, encoding="utf-8") as f:
            proof_text = f.read()
        if not re.search(rf"\b(?:theorem|lemma)\s+{re.escape(theorem)}\b",
                         proof_text):
            result["failures"].append(
                f"theorem '{theorem}' not declared in {lean_file}")
        statement = cfg.get("statement")
        if statement:
            norm = lambda s: re.sub(r"\s+", " ", s).strip()
            if norm(statement) not in norm(proof_text):
                result["failures"].append(
                    "declared statement not found verbatim (up to whitespace) "
                    f"in {lean_file}")

        code, out, err, elapsed = run_command([binary, lean_file], cwd=tmp,
                                              timeout=300)
        run_info = {"exit_code": code, "stdout": out, "stderr": err,
                    "elapsed_seconds": round(elapsed, 3)}
        if code != 0:
            result["failures"].append(
                f"lean recompilation failed (exit {code}): "
                f"{(err or out).strip()[:500]}")
        else:
            result["steps"].append(
                f"lean kernel accepted {lean_file} in {elapsed:.3f}s")
            # Audit copy: same proof plus an axiom query. The original file
            # is not modified.
            audit_name = "_reverify_axioms.lean"
            with open(os.path.join(tmp, audit_name), "w",
                      encoding="utf-8") as f:
                f.write(proof_text)
                if not proof_text.endswith("\n"):
                    f.write("\n")
                f.write(f"#print axioms {theorem}\n")
            acode, aout, aerr, aelapsed = run_command(
                [binary, audit_name], cwd=tmp, timeout=300)

            run_info["axioms_run"] = {"exit_code": acode, "stdout": aout,
                                      "stderr": aerr,
                                      "elapsed_seconds": round(aelapsed, 3)}
            if acode != 0:
                result["failures"].append(
                    f"axiom extraction failed (exit {acode}): "
                    f"{(aerr or aout).strip()[:500]}")
            else:
                axioms = None
                if "does not depend on any axioms" in aout:
                    axioms = []
                else:
                    m = re.search(r"depends on axioms:\s*\[([^\]]*)\]", aout)
                    if m:
                        axioms = [a.strip().strip("'\"")
                                  for a in m.group(1).split(",") if a.strip()]
                if axioms is None:
                    result["failures"].append(
                        f"could not parse axiom list from lean output: {aout.strip()[:300]}")
                else:
                    result["lean"]["actual_axioms"] = axioms
                    result["steps"].append(
                        f"axioms actually used: {axioms if axioms else '[]'}")
                    extra = [a for a in axioms if a not in allowed]
                    if extra:
                        result["failures"].append(
                            f"axioms used but not allowed by the certificate: {extra}")
                    else:
                        result["steps"].append(
                            "all axioms used are within the certificate's allowed list")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    result["run"] = run_info
    level = "L3" if not result["failures"] else "L0"
    result["verdict_level"] = level
    result["passed"] = level == "L3"
    return result


def verify_certificate(cert: dict, source: str) -> dict:
    """Core verification path. Independent of `create`: reads only the
    certificate and the files it names."""
    result = {
        "checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tool_versions_at_verification": tool_versions(),
        "steps": [],
        "failures": [],
        "warnings": [],
    }

    # Step 1: every file named in the certificate must exist in the source
    # and match its recorded hash.
    for entry in cert["files"]:
        path = os.path.join(source, entry["path"])
        if not os.path.isfile(path):
            result["failures"].append(f"missing file: {entry['path']}")
            continue
        actual = sha256_file(path)
        ok = actual == entry["sha256"]
        result["steps"].append(
            f"hash check {entry['path']}: {'OK' if ok else 'MISMATCH'}")
        if not ok:
            result["failures"].append(
                f"hash mismatch for {entry['path']}: certificate {entry['sha256']}, actual {actual}")

    if cert["claim"]["type"] == "lean-proof":
        return verify_lean(cert, source, result)

    level = "L0"
    run_info = {}
    if not result["failures"]:
        # Step 2: copy to a clean directory and re-run as a black box.
        tmp = tempfile.mkdtemp(prefix="reverify-clean-")
        try:
            for entry in cert["files"]:
                shutil.copy2(os.path.join(source, entry["path"]),
                             os.path.join(tmp, entry["path"]))
            code, out, err, elapsed = run_command(cert["command"], cwd=tmp)
            run_info = {"exit_code": code, "stdout": out, "stderr": err,
                        "elapsed_seconds": round(elapsed, 3)}
            exp = cert["expected"]
            if code != exp["exit_code"]:
                result["failures"].append(
                    f"exit code mismatch: expected {exp['exit_code']}, got {code}")
            if sha256_bytes(out.encode("utf-8")) != exp["stdout_sha256"]:
                result["failures"].append(
                    "stdout mismatch: reproduced output differs from the certificate's expected output")
                result["steps"].append(f"reproduced stdout was: {out!r}")
            if not result["failures"]:
                level = "L1"
                result["steps"].append(
                    f"clean re-run reproduced the expected output in {elapsed:.3f}s")
                # Step 3a (optional, Phase 2): properties declared in the
                # certificate itself — extra invocations whose expected
                # outcomes were written from the claim, executed here by the
                # verifier. This is what catches defects that reproduce the
                # recorded case perfectly but break the claim on other inputs.
                if cert.get("properties"):
                    props_ok = True
                    for prop in cert["properties"]:
                        pcode, pout, perr, pelapsed = run_command(
                            prop["command"], cwd=tmp)
                        exp_out = prop.get("expected_stdout", "")
                        exp_hash = prop.get("expected_stdout_sha256") or \
                            sha256_bytes(exp_out.encode("utf-8"))
                        ok = (pcode == prop.get("expected_exit_code", 0)
                              and sha256_bytes(pout.encode("utf-8")) == exp_hash)
                        result["steps"].append(
                            f"property '{prop.get('name', '?')}': "
                            f"{'OK' if ok else 'FAILED'}")
                        if not ok:
                            props_ok = False
                            result["failures"].append(
                                f"declared property '{prop.get('name', '?')}' failed: "
                                f"expected exit {prop.get('expected_exit_code', 0)} and "
                                f"stdout {exp_out!r}, got exit {pcode} and stdout {pout!r}")
                    if props_ok:
                        level = "L2"
                        result["steps"].append(
                            "declared properties all passed; verdict raised to L2")
                    else:
                        level = "L0"
                # Step 3b (optional): independent property checks, shipped as
                # a separate checker file and written from the claim.
                if cert.get("checker_command") and not result["failures"]:
                    ccode, cout, cerr, celapsed = run_command(
                        cert["checker_command"], cwd=tmp)
                    run_info["checker"] = {
                        "exit_code": ccode, "stdout": cout, "stderr": cerr,
                        "elapsed_seconds": round(celapsed, 3)}
                    if ccode == 0:
                        level = "L2"
                        result["steps"].append(
                            f"independent property checks passed in {celapsed:.3f}s")
                    else:
                        result["failures"].append(
                            f"independent property checks failed (exit {ccode}): {cerr.strip() or cout.strip()}")
                        level = "L0"
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    result["run"] = run_info
    result["verdict_level"] = level
    result["passed"] = level in ("L1", "L2", "L3") and not result["failures"]
    return result


def render_report(cert: dict, result: dict) -> str:
    level = result["verdict_level"]
    status = "PASS" if result["passed"] else "FAIL"
    lines = []
    lines.append(f"# ReVerify trust report — {cert['id']}")
    lines.append("")
    lines.append(f"**Claim:** {cert['claim']['text']}")
    lines.append("")
    lines.append(f"**Claim type:** {cert['claim']['type']}")
    lines.append("")
    lines.append(f"**Verdict: {status} at level {level}**")
    lines.append("")
    lines.append(f"> {level}: {LEVEL_DEFS[level]}")
    lines.append("")
    lines.append("This report never issues a blanket \"approved\". The level above "
                 "is the strongest statement the recorded evidence supports.")
    lines.append("")
    lines.append("## What was checked")
    lines.append("")
    for entry in cert["files"]:
        lines.append(f"- File `{entry['path']}` (role: {entry['role']}), SHA-256 `{entry['sha256']}`")
    lines.append(f"- Command re-run in a clean directory with a minimal environment: "
                 f"`{' '.join(cert['command'])}`")
    if cert.get("checker_command"):
        lines.append(f"- Independent property checks: `{' '.join(cert['checker_command'])}`")
    if cert.get("properties"):
        for prop in cert["properties"]:
            lines.append(f"- Declared property `{prop.get('name', '?')}`: "
                         f"`{' '.join(prop['command'])}` → expected stdout "
                         f"`{prop.get('expected_stdout', '').strip()}`")
    if result.get("lean"):
        lean = result["lean"]
        lines.append(f"- Lean file: `{lean.get('file')}`, theorem: `{lean.get('theorem')}`")
        lines.append(f"- Lean toolchain: {lean.get('version', 'not found')}")
        lines.append(f"- Axioms allowed by the certificate: {lean.get('allowed_axioms')}")
        lines.append(f"- Axioms actually used: {lean.get('actual_axioms', 'not extracted')}")
    lines.append(f"- Seed recorded in certificate: {cert.get('seed')}")
    lines.append("")
    lines.append("Steps performed:")
    for s in result["steps"]:
        lines.append(f"- {s}")
    lines.append("")
    if result["failures"]:
        lines.append("## Failures")
        lines.append("")
        for f_ in result["failures"]:
            lines.append(f"- {f_}")
        lines.append("")
    if result["warnings"]:
        lines.append("## Warnings")
        lines.append("")
        for w in result["warnings"]:
            lines.append(f"- {w}")
        lines.append("")
    lines.append("## Run record")
    lines.append("")
    run = result.get("run") or {}
    lines.append(f"- Checked at (UTC): {result['checked_utc']}")
    lines.append(f"- Tool versions at verification: {json.dumps(result['tool_versions_at_verification'], ensure_ascii=False)}")
    lines.append(f"- Tool versions at creation: {json.dumps(cert.get('tool_versions_at_creation', {}), ensure_ascii=False)}")
    if run:
        lines.append(f"- Re-run exit code: {run.get('exit_code')}, elapsed: {run.get('elapsed_seconds')}s")
        lines.append(f"- Re-run stdout: `{run.get('stdout', '').strip()}`")
    lines.append("")
    lines.append("## Not verified")
    lines.append("")
    lines.append("The following were **not** checked by this verification, and the "
                 "verdict above says nothing about them:")
    lines.append("")
    for item in cert.get("not_verified", DEFAULT_NOT_VERIFIED):
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## How to reproduce this check")
    lines.append("")
    lines.append("1. Place the files listed above in a directory (their SHA-256 hashes must match).")
    lines.append("2. Run: `python3 reverify.py verify --source <dir> --cert <certificate.json> --report <report.md>`")
    lines.append("3. The verdict and level in the new report should match this one; if they differ, the difference is itself the finding.")
    lines.append("")
    lines.append("---")
    lines.append("Generated by ReVerify v0. AI assistance was used in building this tool and is disclosed in the project README. Deterministic mechanisms, not a model, decided this verdict.")
    lines.append("")
    return "\n".join(lines)


def cmd_verify(args) -> int:
    with open(args.cert, encoding="utf-8") as f:
        cert = json.load(f)
    source = os.path.abspath(args.source)
    result = verify_certificate(cert, source)
    report = render_report(cert, result)
    with open(args.report, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"report written: {args.report}")
    print(f"verdict: {'PASS' if result['passed'] else 'FAIL'} at {result['verdict_level']}")
    for fail in result["failures"]:
        print(f"failure: {fail}")
    return 0 if result["passed"] else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="reverify", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_create = sub.add_parser("create", help="create a certificate (generator side)")
    p_create.add_argument("--source", required=True)
    p_create.add_argument("--out", required=True)
    p_create.add_argument("--id", required=True)
    p_create.add_argument("--claim-text", required=True)
    p_create.add_argument("--claim-type", default="python-result",
                          choices=["python-result", "lean-proof"])
    p_create.add_argument("--command", required=True)
    p_create.add_argument("--checker", default=None,
                          help="filename inside the source dir with independent property checks")
    p_create.add_argument("--properties-json", default=None,
                          help="path to a JSON list of declared properties "
                               "(extra invocations with claim-derived expected outcomes)")
    p_create.add_argument("--theorem", default=None,
                          help="for lean-proof claims: the theorem name to check")
    p_create.add_argument("--allowed-axioms", default="",
                          help="for lean-proof claims: comma-separated allowed axioms")
    p_create.add_argument("--lean-file", default=None,
                          help="for lean-proof claims: main .lean file in the source dir")
    p_create.add_argument("--seed", type=int, default=0)
    p_create.add_argument("--not-verified", action="append", default=[])
    p_create.set_defaults(func=cmd_create)

    p_verify = sub.add_parser("verify", help="verify a certificate (independent side)")
    p_verify.add_argument("--source", required=True)
    p_verify.add_argument("--cert", required=True)
    p_verify.add_argument("--report", required=True)
    p_verify.set_defaults(func=cmd_verify)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
