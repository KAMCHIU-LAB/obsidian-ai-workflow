"""Prepare local Obsidian notes for AI review and save explicitly accepted proposals."""

import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
from urllib.parse import quote

from ollama_local import suggest


VERSION = 1
MODES = ("triage", "weekly", "retrieve", "closeout", "handoff")
KINDS = ("route", "action", "link", "duplicate", "question", "recap", "answer", "decision", "lesson")
BASES = ("source", "suggestion")
MAX_NOTES = 8
MAX_NOTE_BYTES = 16_000
MAX_JSON_BYTES = 512_000
SAFE_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,31}")
SAFE_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def fields(value, expected, label):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ValueError(f"{label} must contain exactly: {', '.join(expected)}")


def line(value, limit, label):
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > limit
        or CONTROL.search(value)
    ):
        raise ValueError(f"{label} must be a single non-empty line of at most {limit} characters")
    return value


def items(value, limit, label):
    if not isinstance(value, list) or not 1 <= len(value) <= limit:
        raise ValueError(f"{label} must contain 1 to {limit} entries")
    return value


def note_path(root, name):
    line(name, 512, "Note path")
    relative = PurePosixPath(name)
    if (
        relative.is_absolute()
        or relative.as_posix() != name
        or any(part.startswith(".") for part in relative.parts)
        or any(ch in name for ch in ("\\", ":"))
        or relative.suffix != ".md"
    ):
        raise ValueError(f"Expected a vault-relative Markdown path: {name}")
    path = root
    for part in relative.parts:
        path /= part
        if path.is_symlink():
            raise ValueError(f"Symlink notes or folders are unsupported: {name}")
    if not path.is_file():
        raise ValueError(f"Note not found: {name}")
    return path


def snapshot(root, name):
    path = note_path(root, name)
    with path.open("rb") as stream:
        data = stream.read(MAX_NOTE_BYTES + 1)
    if len(data) > MAX_NOTE_BYTES:
        raise ValueError(f"Note above {MAX_NOTE_BYTES} bytes; prepare a smaller local excerpt: {name}")
    return {"path": name, "sha256": hashlib.sha256(data).hexdigest(), "text": data.decode("utf-8")}


def decode_json(text):
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(text, object_pairs_hook=unique_keys)


def read_json(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_JSON_BYTES + 1)
    if len(data) > MAX_JSON_BYTES:
        raise ValueError(f"JSON file exceeds size limit: {path.name}")
    return decode_json(data.decode("utf-8"))


def packet(root, mode, names):
    items(names, MAX_NOTES, "Source paths")
    if len(set(names)) != len(names):
        raise ValueError("Source paths must be unique")
    return {"version": VERSION, "mode": mode, "sources": [snapshot(root, name) for name in names]}


def validate_packet(root, bundle):
    fields(bundle, ("version", "mode", "sources"), "Packet")
    if type(bundle["version"]) is not int or bundle["version"] != VERSION:
        raise ValueError(f"Expected schema version {VERSION}")
    if bundle["mode"] not in MODES:
        raise ValueError("Unknown review mode")

    sources = {}
    for source in items(bundle["sources"], MAX_NOTES, "Sources"):
        fields(source, ("path", "sha256", "text"), "Source")
        name = line(source["path"], 512, "Source path")
        if name in sources or source != snapshot(root, name):
            raise ValueError(f"Duplicate, stale or altered source: {name}")
        sources[name] = source["text"]
    return sources


def validate(root, bundle, result):
    sources = validate_packet(root, bundle)
    fields(result, ("version", "proposals"), "Proposal document")
    if type(result["version"]) is not int or result["version"] != VERSION:
        raise ValueError(f"Expected schema version {VERSION}")
    proposals = {}
    for item in items(result["proposals"], 40, "Proposals"):
        fields(item, ("id", "kind", "basis", "text", "evidence"), "Proposal")
        key = line(item["id"], 32, "Proposal ID")
        if not SAFE_ID.fullmatch(key) or key in proposals:
            raise ValueError(f"Invalid or duplicate proposal ID: {key}")
        if item["kind"] not in KINDS or item["basis"] not in BASES:
            raise ValueError(f"Unknown kind or basis: {key}")
        line(item["text"], 300, "Proposal text")

        cited = set()
        for entry in items(item["evidence"], MAX_NOTES, "Evidence"):
            fields(entry, ("source", "quote"), "Evidence item")
            name = line(entry["source"], 512, "Evidence path")
            excerpt = line(entry["quote"], 300, "Evidence quote")
            if len(excerpt.strip()) < 8:
                raise ValueError(f"{key} needs an evidence quote of at least eight characters")
            if name not in sources or excerpt not in sources[name]:
                raise ValueError(f"{key} cites text outside its stated source: {name}")
            cited.add(name)
        if item["kind"] in ("link", "duplicate") and len(cited) < 2:
            raise ValueError(f"{key} needs evidence from two distinct sources")
        proposals[key] = item
    return proposals


def review_token(bundle, result):
    canonical = json.dumps([bundle, result], sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def markdown_text(value):
    return re.sub(r"([\\\x60*_\[\]{}~<>&!$|#])", r"\\\1", value)


def render(mode, proposals, preview):
    header = (
        "# AI 审阅预览\n\n所有条目仍需人工确认。\n"
        if preview
        else f'---\nreview_state: "待落实"\nmode: "{mode}"\nreviewed_on: {date.today().isoformat()}\n---'
             "\n\n# 已采纳的 AI 建议\n\n请核对原文并在 Obsidian 落实。处理完后将审阅状态改为「已处理」。\n"
    )
    blocks = [header]
    for key, item in proposals.items():
        blocks.append(f"\n## {key} · {item['kind']} · {item['basis']}\n\n")
        prefix = "- " if preview else "- [ ] "
        blocks.append(prefix + markdown_text(item["text"]) + "\n")
        for entry in item["evidence"]:
            name = entry["source"]
            label = markdown_text(PurePosixPath(name).stem)
            target = "../" + quote(name, safe="/")
            reference = markdown_text(name) if preview else f"[{label}]({target})"
            blocks.append(f"  - {reference} · {markdown_text(entry['quote'])}\n")
    return "".join(blocks)


def save_review(root, name, content):
    if not SAFE_NAME.fullmatch(name):
        raise ValueError("Review name must contain only lowercase ASCII letters, digits and hyphens")
    folder = root / "Reviews"
    if folder.is_symlink():
        raise ValueError("Reviews must be a real folder")
    folder.mkdir(exist_ok=True)
    target = folder / f"{name}.md"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder) as stream:
        stream.write(content)
        stream.flush()
        os.link(stream.name, target)
    return target.relative_to(root).as_posix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("packet", help="Read only the explicitly listed notes")
    pack.add_argument("--mode", choices=MODES, required=True)
    pack.add_argument("notes", nargs="+")
    local = commands.add_parser("suggest-local", help="Draft proposals using an installed Ollama model")
    local.add_argument("--packet", type=Path, required=True)
    local.add_argument("--model", required=True)
    local.add_argument("--question")
    for name in ("preview", "apply"):
        command = commands.add_parser(name)
        command.add_argument("--packet", type=Path, required=True)
        command.add_argument("--proposals", type=Path, required=True)
        if name == "apply":
            command.add_argument("--name", required=True)
            command.add_argument("--accept", action="append", required=True)
            command.add_argument("--review-token", required=True)

    args = parser.parse_args()
    try:
        root = args.vault.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("--vault must be a directory")
        if args.command == "packet":
            print(json.dumps(packet(root, args.mode, args.notes), ensure_ascii=False, indent=2))
            return
        bundle = read_json(args.packet)
        if args.command == "suggest-local":
            validate_packet(root, bundle)
            question = line(args.question, 500, "Review question") if args.question is not None else ""
            if bundle["mode"] == "retrieve" and not question:
                raise ValueError("Retrieval requires --question")
            result = decode_json(suggest(args.model, bundle, question, KINDS, BASES))
            validate(root, bundle, result)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        result = read_json(args.proposals)
        proposals = validate(root, bundle, result)
        token = review_token(bundle, result)
        if args.command == "preview":
            print(render(bundle["mode"], proposals, preview=True), end="")
            print(f"\nReview token: {token}")
            return
        if args.review_token != token:
            raise ValueError("Preview token does not match this packet and proposal document")
        accepted = set(args.accept)
        if len(accepted) != len(args.accept) or not accepted <= proposals.keys():
            raise ValueError("Acceptance IDs must be unique and present in this proposal document")
        selected = {key: item for key, item in proposals.items() if key in accepted}
        path = save_review(root, args.name, render(bundle["mode"], selected, preview=False))
        print(path)
    except (ValueError, OSError) as error:
        parser.exit(1, f"Review stopped: {error}\n")


if __name__ == "__main__":
    main()
