"""Allow only build-generated inline scripts in the static sandbox."""

import base64
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inline = False
        self.hashes = set()

    def handle_starttag(self, tag, attrs):
        self.inline = tag == "script" and "src" not in dict(attrs)

    def handle_endtag(self, tag):
        self.inline = False

    def handle_data(self, data):
        if self.inline and data.strip():
            digest = base64.b64encode(hashlib.sha256(data.encode()).digest()).decode()
            self.hashes.add(f"'sha256-{digest}'")


def build(root):
    parser = Scripts()
    for page in (root / "site").rglob("*.html"):
        parser.feed(page.read_text())
    parser.close()
    assert parser.hashes
    target = root / "vercel.json"
    config = json.loads(target.read_text())
    header = next(
        h
        for h in config["headers"][0]["headers"]
        if h["key"] == "Content-Security-Policy"
    )
    script = "script-src 'self'"
    policy = header["value"].replace(
        script, script + " " + " ".join(sorted(parser.hashes))
    )
    assert len(policy) < 7500 and "script-src 'self' 'sha256-" in policy
    header["value"] = policy
    target.write_text(json.dumps(config, indent=2) + "\n")


if __name__ == "__main__":
    build(Path("artifacts/host"))
