#!/usr/bin/env python3
"""Keep the plugin count in README.md in sync with the Loon plugin index."""
import json
import pathlib
import re
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
INDEX = "https://lwn666.github.io/plugins/data/plugins.json"


def main():
    with urllib.request.urlopen(INDEX, timeout=30) as r:
        data = json.load(r)
    count = int(data["count"])
    text = README.read_text(encoding="utf-8")
    new, n = re.subn(
        r"(<!-- plugin-count -->)\d+(<!-- /plugin-count -->)",
        rf"\g<1>{count}\g<2>",
        text,
    )
    if n == 0:
        raise SystemExit("plugin-count markers not found in README.md")
    if new != text:
        README.write_text(new, encoding="utf-8")
        print(f"plugin count -> {count}")
    else:
        print(f"plugin count unchanged ({count})")


if __name__ == "__main__":
    main()
