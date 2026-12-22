"""`tools/formula_update.py` on a sample formula and a sample `checksums.txt`, with the download faked."""

import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import formula_update  # noqa: E402

PLATFORMS = ("darwin-arm64", "darwin-amd64", "linux-arm64", "linux-amd64")
BASE = "https://github.com/roselabs-io/sample/releases/download"


def pairs(tag: str, digits: str) -> str:
    return "".join(
        f'      url "{BASE}/{tag}/sample-{tag}-{platform}.tar.gz"\n      sha256 "{digit * 64}"\n'
        for platform, digit in zip(PLATFORMS, digits)
    )


def formula(tag: str, digits: str) -> str:
    return f'class Sample < Formula\n  license "MIT"\n{pairs(tag, digits)}end\n'


def checksums(platforms: tuple[str, ...]) -> str:
    lines = [f"{digit * 64}  sample-v1.10.0-{platform}.tar.gz\n" for platform, digit in zip(platforms, "abcd")]
    return f"{'e' * 64}  sample-v1.10.0-windows-amd64.zip\n" + "".join(lines)


class FormulaUpdateTest(unittest.TestCase):
    def run_script(self, release: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "Formula", "sample.rb")
            path.parent.mkdir()
            path.write_text(formula("v1.9.0", "1234"))
            previous = os.getcwd()
            os.chdir(directory)
            try:
                with (
                    mock.patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, release)) as curl,
                    mock.patch("sys.stderr", new_callable=io.StringIO),
                ):
                    status = formula_update.main(["sample", "v1.10.0"])
            finally:
                os.chdir(previous)
            self.assertEqual(curl.call_args.args[0][-1], f"{BASE}/v1.10.0/checksums.txt")
            return status, path.read_text()

    def test_rewrites_the_four_url_and_sha256_pairs(self) -> None:
        self.assertEqual(self.run_script(checksums(PLATFORMS)), (0, formula("v1.10.0", "abcd")))

    def test_leaves_the_formula_when_an_archive_has_no_checksum(self) -> None:
        self.assertEqual(self.run_script(checksums(PLATFORMS[:3])), (1, formula("v1.9.0", "1234")))


if __name__ == "__main__":
    unittest.main()
