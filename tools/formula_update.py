"""Point `Formula/<tool>.rb` at a release of `roselabs-io/<tool>`: `formula_update.py <tool> <tag>`.

Rewrites each release archive's `url` line and the `sha256` line under it from the release's `checksums.txt`.
The formula is written only when all four archives are found in both files.
"""

import re
import sys
import urllib.request
from pathlib import Path

PLATFORMS = ("darwin-arm64", "darwin-amd64", "linux-arm64", "linux-amd64")
DOWNLOAD = "https://github.com/roselabs-io/{tool}/releases/download/{tag}/{name}"


def read_checksums(tool: str, tag: str) -> str:
    url = DOWNLOAD.format(tool=tool, tag=tag, name="checksums.txt")
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read().decode()


def update(formula: str, checksums: str, tool: str, tag: str) -> str:
    digests = {name: digest for digest, name in re.findall(r"^([0-9a-f]{64}) [ *](\S+)$", checksums, re.MULTILINE)}
    for platform in PLATFORMS:
        name = f"{tool}-{tag}-{platform}.tar.gz"
        if name not in digests:
            raise ValueError(f"checksums.txt of {tool} {tag} has no {name}")
        url = DOWNLOAD.format(tool=tool, tag=tag, name=name)
        formula, count = re.subn(
            rf'(url ")[^"]*-{platform}\.tar\.gz("\s+sha256 ")[0-9a-f]{{64}}(")',
            rf"\g<1>{url}\g<2>{digests[name]}\g<3>",
            formula,
        )
        if count != 1:
            raise ValueError(f"Formula/{tool}.rb has {count} url and sha256 pairs for {platform}, expected 1")
    return formula


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: formula_update.py <tool> <tag>", file=sys.stderr)
        return 2
    tool, tag = argv
    path = Path("Formula") / f"{tool}.rb"
    try:
        path.write_text(update(path.read_text(), read_checksums(tool, tag), tool, tag))
    except (OSError, ValueError) as error:
        print(f"{tool} {tag}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
