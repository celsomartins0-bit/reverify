#!/usr/bin/env python3
"""Testes automáticos do ReVerify v0. Só biblioteca padrão (unittest).

Corre com: python3 -m unittest test_reverify -v   (nesta pasta)
ou:       python3 test_reverify.py
"""

import importlib.util
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "reverify", os.path.join(HERE, "reverify.py"))
reverify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reverify)


def write_program(directory, source):
    with open(os.path.join(directory, "program.py"), "w") as f:
        f.write(source)


def make_cert(directory, case_id="teste", checker=False):
    files = [{"path": "program.py",
              "sha256": reverify.sha256_file(
                  os.path.join(directory, "program.py")),
              "role": "program"}]
    cert = {
        "format_version": "1",
        "id": case_id,
        "created_utc": "test",
        "claim": {"type": "python-result", "text": "programa imprime 42"},
        "files": files,
        "command": [sys.executable, "program.py"],
        "seed": 0,
        "tool_versions_at_creation": reverify.tool_versions(),
        "expected": {"exit_code": 0, "stdout": "42\n",
                     "stdout_sha256": reverify.sha256_bytes(b"42\n")},
        "not_verified": list(reverify.DEFAULT_NOT_VERIFIED),
    }
    if checker:
        files.append({"path": "checker.py",
                      "sha256": reverify.sha256_file(
                          os.path.join(directory, "checker.py")),
                      "role": "checker"})
        cert["checker_command"] = [sys.executable, "checker.py"]
    return cert


class TestVerify(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="reverify-test-")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_correct_program_passes_L1(self):
        write_program(self.tmp, "print(42)\n")
        result = reverify.verify_certificate(make_cert(self.tmp), self.tmp)
        self.assertTrue(result["passed"])
        self.assertEqual(result["verdict_level"], "L1")

    def test_wrong_output_fails_L0(self):
        write_program(self.tmp, "print(43)\n")
        result = reverify.verify_certificate(make_cert(self.tmp), self.tmp)
        self.assertFalse(result["passed"])
        self.assertEqual(result["verdict_level"], "L0")
        self.assertTrue(any("stdout mismatch" in f
                            for f in result["failures"]))

    def test_tampered_file_fails_hash(self):
        write_program(self.tmp, "print(42)\n")
        cert = make_cert(self.tmp)
        write_program(self.tmp, "print(42)  # adulterado\n")
        result = reverify.verify_certificate(cert, self.tmp)
        self.assertFalse(result["passed"])
        self.assertTrue(any("hash mismatch" in f
                            for f in result["failures"]))

    def test_missing_file_fails(self):
        write_program(self.tmp, "print(42)\n")
        cert = make_cert(self.tmp)
        os.remove(os.path.join(self.tmp, "program.py"))
        result = reverify.verify_certificate(cert, self.tmp)
        self.assertFalse(result["passed"])

    def test_checker_passes_L2(self):
        write_program(self.tmp, "print(42)\n")
        with open(os.path.join(self.tmp, "checker.py"), "w") as f:
            f.write("import subprocess, sys\n"
                    "out = subprocess.run([sys.executable, 'program.py'],"
                    " capture_output=True, text=True)\n"
                    "assert int(out.stdout.strip()) % 2 == 0\n"
                    "assert int(out.stdout.strip()) == 6 * 7\n")
        cert = make_cert(self.tmp, checker=True)
        result = reverify.verify_certificate(cert, self.tmp)
        self.assertTrue(result["passed"])
        self.assertEqual(result["verdict_level"], "L2")

    def test_checker_failure_drops_to_L0(self):
        # Programa reproduz a saída registada mas viola a propriedade
        # independente: o certificado diz 42, o checker exige par E igual a 6*7
        # — aqui usamos 44, que reproduz o seu próprio certificado mas falha
        # a propriedade. Simula o caso em que o resultado esperado foi gerado
        # por código defeituoso.
        write_program(self.tmp, "print(44)\n")
        with open(os.path.join(self.tmp, "checker.py"), "w") as f:
            f.write("import subprocess, sys\n"
                    "out = subprocess.run([sys.executable, 'program.py'],"
                    " capture_output=True, text=True)\n"
                    "assert int(out.stdout.strip()) == 6 * 7, 'propriedade falhou'\n")
        cert = make_cert(self.tmp, checker=True)
        cert["expected"] = {"exit_code": 0, "stdout": "44\n",
                            "stdout_sha256": reverify.sha256_bytes(b"44\n")}
        result = reverify.verify_certificate(cert, self.tmp)
        self.assertFalse(result["passed"])
        self.assertEqual(result["verdict_level"], "L0")

    def test_report_has_mandatory_not_verified_section(self):
        write_program(self.tmp, "print(42)\n")
        cert = make_cert(self.tmp)
        result = reverify.verify_certificate(cert, self.tmp)
        report = reverify.render_report(cert, result)
        self.assertIn("## Not verified", report)
        self.assertIn("L1", report)
        self.assertIn("never issues a blanket", report)
        for item in cert["not_verified"]:
            self.assertIn(item, report)

    # ---- Phase 2: declared properties (L2 mechanism) ----

    def _masked_defect_setup(self, defect=False):
        """Program whose recorded output is identical in the correct and
        defective versions; only a declared property (another input, with
        the expected outcome written from the claim) separates them."""
        if defect:
            src = ("import sys\n"
                   "vals = [int(x) for x in sys.argv[1].split(',')]\n"
                   "print(sum(set(vals)))\n")  # defeito: ignora duplicados
        else:
            src = ("import sys\n"
                   "vals = [int(x) for x in sys.argv[1].split(',')]\n"
                   "print(sum(vals))\n")
        with open(os.path.join(self.tmp, "program.py"), "w") as f:
            f.write(src)
        cert = {
            "format_version": "1",
            "id": "propriedades",
            "created_utc": "test",
            "claim": {"type": "python-result",
                      "text": "soma todos os elementos, incluindo repetidos"},
            "files": [{"path": "program.py",
                       "sha256": reverify.sha256_file(
                           os.path.join(self.tmp, "program.py")),
                       "role": "program"}],
            "command": [sys.executable, "program.py", "1,2,3"],
            "seed": 0,
            "tool_versions_at_creation": reverify.tool_versions(),
            "expected": {"exit_code": 0, "stdout": "6\n",
                         "stdout_sha256": reverify.sha256_bytes(b"6\n")},
            "properties": [{
                "name": "duplicados-contam",
                "command": [sys.executable, "program.py", "5,5"],
                "expected_exit_code": 0,
                "expected_stdout": "10\n",
            }],
            "not_verified": list(reverify.DEFAULT_NOT_VERIFIED),
        }
        return cert

    def test_declared_properties_pass_L2(self):
        cert = self._masked_defect_setup(defect=False)
        result = reverify.verify_certificate(cert, self.tmp)
        self.assertTrue(result["passed"])
        self.assertEqual(result["verdict_level"], "L2")

    def test_declared_properties_catch_masked_defect(self):
        cert = self._masked_defect_setup(defect=True)
        result = reverify.verify_certificate(cert, self.tmp)
        self.assertFalse(result["passed"])
        self.assertEqual(result["verdict_level"], "L0")
        self.assertTrue(any("declared property" in f
                            for f in result["failures"]))
        # A reprodução simples (L1) passou: a saída registada é idêntica.
        self.assertTrue(any("reproduced the expected output" in s
                            for s in result["steps"]))

    # ---- Phase 2: Lean path (L3) ----

    def _lean_cert(self, source_text, theorem="add_comm_example"):
        with open(os.path.join(self.tmp, "proof.lean"), "w") as f:
            f.write(source_text)
        return {
            "format_version": "1",
            "id": "lean-teste",
            "created_utc": "test",
            "claim": {"type": "lean-proof",
                      "text": "a + b = b + a para naturais"},
            "files": [{"path": "proof.lean",
                       "sha256": reverify.sha256_file(
                           os.path.join(self.tmp, "proof.lean")),
                       "role": "proof"}],
            "command": ["lean", "proof.lean"],
            "seed": 0,
            "tool_versions_at_creation": reverify.tool_versions(),
            "expected": {"exit_code": 0, "stdout": "",
                         "stdout_sha256": reverify.sha256_bytes(b"")},
            "lean": {"file": "proof.lean", "theorem": theorem,
                     "allowed_axioms": []},
            "not_verified": list(reverify.DEFAULT_NOT_VERIFIED),
        }

    @unittest.skipUnless(reverify.find_lean_binary({}),
                         "sem toolchain Lean local")
    def test_lean_correct_proof_passes_L3(self):
        cert = self._lean_cert(
            "theorem add_comm_example (a b : Nat) : a + b = b + a := "
            "Nat.add_comm a b\n")
        result = reverify.verify_certificate(cert, self.tmp)
        self.assertTrue(result["passed"], result["failures"])
        self.assertEqual(result["verdict_level"], "L3")
        self.assertEqual(result["lean"]["actual_axioms"], [])

    @unittest.skipUnless(reverify.find_lean_binary({}),
                         "sem toolchain Lean local")
    def test_lean_hidden_axiom_is_rejected(self):
        cert = self._lean_cert(
            "axiom cheat (a b : Nat) : a + b = b + a\n\n"
            "theorem add_comm_example (a b : Nat) : a + b = b + a := "
            "cheat a b\n")
        result = reverify.verify_certificate(cert, self.tmp)
        self.assertFalse(result["passed"])
        self.assertEqual(result["verdict_level"], "L0")
        self.assertTrue(any("not allowed" in f
                            for f in result["failures"]))

    def test_schema_file_is_valid_json_and_requires_not_verified(self):
        with open(os.path.join(HERE, "certificate.schema.json")) as f:
            schema = json.load(f)
        self.assertIn("not_verified", schema["required"])
        self.assertEqual(schema["properties"]["format_version"]["const"], "1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
