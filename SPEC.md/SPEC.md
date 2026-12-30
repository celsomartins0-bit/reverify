# ReVerify certificate format — specification v1

Status: version 1, as implemented by ReVerify v0 (`code/reverify.py`).
Licence for this document: CC BY 4.0 (see `LICENSE-CC-BY-4.0.txt`).

## 1. Purpose

A certificate states a claim and exactly how to check it, so that a third
party who trusts neither the author nor the author's tools can repeat the
check on a clean machine and reach the same verdict — or see precisely where
their run differs. A certificate is a single JSON file conforming to
`code/certificate.schema.json`.

ReVerify does not generate code or proofs, and a certificate never asserts
absolute correctness. It asserts: *these files, under this command, produced
this recorded outcome — and here is how to re-run it.*

## 2. Claim types

| Type | Meaning |
|---|---|
| `python-result` | "This script, on the recorded inputs, produces this output." |
| `lean-proof` | "This file proves this stated theorem, with no axioms beyond those listed." (Checker path implemented in Phase 2; see `lean/DESIGN.md`.) |

## 3. Fields

| Field | Required | Meaning |
|---|---|
| `format_version` | yes | `"1"` for this specification. |
| `id` | yes | Short unique identifier of the certificate. |
| `created_utc` | yes | Creation timestamp (UTC, ISO 8601). |
| `claim.type` | yes | One of the claim types above. |
| `claim.text` | yes | The claim in plain language. A reader must be able to judge what is being claimed without reading code. |
| `files[]` | yes | Every file the check depends on: `path`, `sha256` (SHA-256 of the file bytes), and `role` (`program`, `checker`, `data`, `proof`). |
| `command` | yes | Exact command (argv list) that produces the claimed outcome. |
| `checker_command` | no | Command for independent property checks shipped as a separate `checker` file, written from the claim statement rather than from the implementation. One of the two L2 mechanisms. |
| `properties[]` | no | Declared properties (added in Phase 2): extra invocations of the artefact, each with `name`, `command`, and the expected outcome (`expected_exit_code`, `expected_stdout`) written from the claim statement. The verifier itself executes them in the clean directory and compares outcomes — the second L2 mechanism, and the one that catches defects which reproduce the recorded case exactly but break the claim on other inputs. |
| `lean` | for `lean-proof` | Object with `file` (main proof file), `theorem` (theorem name to check), optional `statement` (checked verbatim, up to whitespace), and `allowed_axioms` (the axioms the claim permits). |
| `seed` | no | Random seed recorded for reproducibility (`0` if not applicable). |
| `tool_versions_at_creation` | no | Tool versions recorded when the certificate was created. |
| `expected.exit_code` | yes | Exit code of the generator-side run. |
| `expected.stdout` | yes | Full standard output of the generator-side run. |
| `expected.stdout_sha256` | yes | SHA-256 of `expected.stdout`; verification compares hashes, so a one-character difference fails. |
| `not_verified` | yes | Non-empty list of what this certificate does **not** establish. A certificate with an empty list is invalid: every check has limits and they must be stated. |

## 4. Verification procedure (normative)

A conforming verifier must:

1. Check that every file in `files[]` is present and its SHA-256 matches.
   Any mismatch ends verification with verdict **L0**.
2. Copy the files into a fresh, empty directory and run `command` there
   with a minimal environment (no inherited shell variables beyond a bare
   `PATH` and locale). The submitted code is run as a black box; the
   verifier must not import it.
3. Compare exit code and the SHA-256 of stdout against `expected`.
   A match establishes **L1**.
4. If `properties` are declared, run each declared invocation in the same
   clean directory and compare exit code and stdout hash against the
   declared expected outcome. If `checker_command` is present, run it too.
   Property checks must have been written from the claim statement, not
   derived from the implementation under check. All passing establishes
   **L2**; any failure returns the verdict to **L0** with the failure
   recorded.
5. For `lean-proof` claims, verification follows the Lean path instead:
   hashes are checked, the proof files are copied to a clean directory and
   recompiled with the Lean binary, and an audit copy with
   `#print axioms <theorem>` appended is compiled to extract the axioms
   actually used. **L3** is issued only when the kernel accepts the
   recompilation and every axiom used is in the certificate's
   `allowed_axioms`; otherwise the verdict is **L0** with the failure
   recorded. (Implemented in Phase 2; in v0 this path was design-only.)

## 5. Verdict levels

| Level | Meaning |
|---|---|
| **L0** | Not checked, or the check failed. No reliance should be placed on the claim. |
| **L1** | Reproduced on a clean machine: hashes match, command re-run in a clean environment, exit code and output match the certificate. |
| **L2** | L1 plus independent property checks, written from the claim, passed. |
| **L3** | Proof checked by a trusted kernel, with axioms listed. |

A report must never display a higher level than the recorded evidence
supports, must always print the level together with its definition, and must
always include the "Not verified" section taken from the certificate. A
report never issues a blanket "approved".

## 6. What a certificate does not do

- It does not establish that the claim is the *right* claim (correct
  statement or specification). That is a human judgement and belongs in the
  "Not verified" section unless separately reviewed.
- It does not establish fitness for any purpose.
- It does not protect against a certificate whose recorded expected outcome
  was itself produced by defective code: verification proves the recorded
  files reproduce the recorded outcome. Independent property checks (L2)
  and kernel checking (L3) exist precisely to narrow that gap, and the
  seeded-defect benchmark (`benchmark/`) measures how often the gap is
  caught in practice.

## 7. Versioning

Breaking changes to field meanings or to the verification procedure require
a new `format_version`. Verifiers must refuse certificates whose
`format_version` they do not implement, rather than guessing.
