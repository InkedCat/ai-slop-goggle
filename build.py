#!/usr/bin/env python3
"""Turn the lists in sources.json into a Brave Search Goggle."""

import datetime
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "ai-slop.goggle"

# https://github.com/brave/goggles-quickstart/blob/main/getting-started.md
MAX_BYTES = 2_000_000
MAX_RULES = 100_000
MAX_RULE_LENGTH = 500
MAX_WILDCARDS = 2
MAX_CARETS = 2

HOST = re.compile(r"(?=.{4,253}$)([a-z0-9_]([a-z0-9_-]{0,61}[a-z0-9_])?\.)+(xn--[a-z0-9-]+|[a-z]{2,63})")
# '$' starts options, '|' is an anchor, ',' separates options.
UNSAFE_PATH = re.compile(r"[\s$|,^]|[^\x21-\x7e]")


class BuildError(Exception):
    pass


def parse_entry(line):
    """Return (host, path), or None if the line can't be used.

    Handles uBlacklist patterns, hosts files and plain example.com/path.
    """
    text = line.strip()
    if text.startswith(("0.0.0.0 ", "127.0.0.1 ")):
        text = text.split()[1]
    text = re.sub(r"^(\*|https?)://", "", text)
    text = re.sub(r"^\*\.", "", text)
    host, slash, path = text.partition("/")
    host = host.lower().removeprefix("www.")
    if not HOST.fullmatch(host):
        return None
    path = re.sub(r"[/*]+$", "", slash + path)
    if UNSAFE_PATH.search(path) or path.count("*") > MAX_WILDCARDS:
        return None
    return host, path


def parse_list(text, section=None):
    entries, rejected = set(), []
    active = section is None
    in_front_matter = False
    for number, raw in enumerate(text.splitlines()):
        line = raw.strip()
        if line == "---" and (number == 0 or in_front_matter):
            in_front_matter = not in_front_matter
            continue
        if section and line.startswith("# -----"):
            active = section in line
        if in_front_matter or not active or not line or line.startswith("#"):
            continue
        entry = parse_entry(line)
        if entry:
            entries.add(entry)
        else:
            rejected.append(line)
    return entries, rejected


def parents(host):
    """example: a.b.com -> b.com"""
    labels = host.split(".")
    return [".".join(labels[i:]) for i in range(1, len(labels) - 1)]


def merge(groups, allowlist):
    """Merge the lists. Discard wins, and redundant rules are dropped."""
    merged = {}
    for action, entries in groups:
        for host, path in entries:
            if not path and host in allowlist:
                continue
            if merged.get((host, path)) != "discard":
                merged[host, path] = action

    def covered(host, path, action):
        broader = [(parent, "") for parent in parents(host)]
        if path:
            broader.append((host, ""))
        return any(merged.get(rule) in ("discard", action) for rule in broader)

    return {(h, p): a for (h, p), a in merged.items() if not covered(h, p, a)}


def to_rule(host, path, action):
    # The host is part of the pattern so that /ai only matches at the root.
    pattern = f"{host}{path}^" if path else ""
    return f"{pattern}${action},site={host}"


def render(meta, sources, merged, today):
    lines = [f"! {key}: {value}" for key, value in meta.items()]
    lines += ["", f"! Generated on {today} by build.py, do not edit by hand.", "! Built from"]
    lines += [f"! - {s['name']}, {s['license']}, {s['homepage']}" for s in sources]
    for action in sorted(set(merged.values())):
        rules = sorted(to_rule(h, p, a) for (h, p), a in merged.items() if a == action)
        lines += ["", f"! {action} ({len(rules)} rules)", *rules]
    return "\n".join(lines) + "\n"


def validate(text):
    if len(text.encode()) > MAX_BYTES:
        raise BuildError("goggle is larger than 2 MB")
    for key in ("name", "description", "public", "author"):
        if not re.search(rf"^! {key}: \S", text, re.M):
            raise BuildError(f"missing metadata: {key}")
    rules = [line for line in text.splitlines() if line and not line.startswith("!")]
    if not 0 < len(rules) <= MAX_RULES:
        raise BuildError(f"{len(rules)} rules, expected 1 to {MAX_RULES}")
    for rule in rules:
        if (
            len(rule) > MAX_RULE_LENGTH
            or rule.count("*") > MAX_WILDCARDS
            or rule.count("^") > MAX_CARETS
            or not re.fullmatch(r"[^\s$]*\$(discard|downrank=([1-9]|10)),site=[a-z0-9._-]+", rule)
        ):
            raise BuildError(f"invalid rule: {rule}")
    return len(rules)


def fetch(url, attempts=3):
    request = urllib.request.Request(url, headers={"User-Agent": "goggle-builder/1.0"})
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read().decode("utf-8")
        except OSError as error:
            if attempt == attempts:
                raise BuildError(f"could not fetch {url}: {error}") from error
            time.sleep(5 * attempt)


def build(config, custom, allowlist, today, fetcher=fetch):
    groups = [("discard", custom)]
    for source in config["sources"]:
        entries = set()
        for url in source["urls"]:
            found, rejected = parse_list(fetcher(url), source.get("section"))
            entries |= found
            for line in rejected:
                print(f"  skipped unusable entry: {line!r}")
        print(f"{source['name']}: {len(entries)} sites")
        if len(entries) < source["min_rules"]:
            raise BuildError(f"{source['name']} has under {source['min_rules']} sites, refusing to build")
        groups.append((source["action"], entries))
    merged = merge(groups, allowlist)
    return render(config["goggle"], config["sources"], merged, today)


def main():
    config = json.loads((ROOT / "sources.json").read_text("utf-8"))
    custom, bad_custom = parse_list((ROOT / "lists/custom.txt").read_text("utf-8"))
    allowed, bad_allowed = parse_list((ROOT / "lists/allowlist.txt").read_text("utf-8"))
    if bad_custom or bad_allowed:
        raise BuildError(f"invalid lines in lists/: {bad_custom + bad_allowed}")
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    text = build(config, custom, {host for host, _ in allowed}, today)
    count = validate(text)
    OUTPUT.write_text(text, "utf-8", newline="\n")
    print(f"Wrote {OUTPUT.name}: {count} rules, {len(text.encode()) / 1000:.0f} kB")


if __name__ == "__main__":
    try:
        main()
    except BuildError as error:
        sys.exit(f"error: {error}")
