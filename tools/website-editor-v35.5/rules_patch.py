"""Add the isolated website editor paths without rewriting existing rules.

This module performs no network requests and no deployment. The installer must
read the currently active source, call prepare_source(), test the result, then
deploy exactly that reviewed source. A changed active ruleset must invalidate
the result. Unsupported or overlapping rules fail closed.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re

BEGIN = "    // STYVOA_WEBSITE_EDITOR_V35:BEGIN\n"
END = "    // STYVOA_WEBSITE_EDITOR_V35:END\n"
COLLECTIONS = ("public_website", "website_editor_drafts", "website_editor_history")
PREFIX = "styWebsiteV35"


class RulesPatchError(ValueError):
    """Rules cannot be safely modified automatically."""


@dataclass(frozen=True)
class Match:
    start: int
    path: str
    opening: int
    closing: int
    depth: int


def _mask(source: str) -> str:
    """Blank strings/comments while preserving offsets, newlines and braces."""
    if not isinstance(source, str) or not source.strip():
        raise RulesPatchError("Firestore rules source is empty.")
    chars = list(source)
    index = 0
    while index < len(source):
        if source.startswith("//", index):
            end = source.find("\n", index)
            end = len(source) if end < 0 else end
        elif source.startswith("/*", index):
            pos = source.find("*/", index + 2)
            if pos < 0:
                raise RulesPatchError("Unclosed rules comment.")
            end = pos + 2
        elif source[index] in "\"'":
            quote, end = source[index], index + 1
            while end < len(source):
                if source[end] == "\\":
                    end += 2
                elif source[end] == quote:
                    end += 1
                    break
                else:
                    end += 1
            else:
                raise RulesPatchError("Unclosed rules string.")
        else:
            index += 1
            continue
        for pos in range(index, min(end, len(source))):
            if chars[pos] not in "\r\n":
                chars[pos] = " "
        index = end
    return "".join(chars)


def _braces(masked: str) -> tuple[dict[int, int], dict[int, int]]:
    stack, pairs, depths = [], {}, {}
    for index, char in enumerate(masked):
        depths[index] = len(stack)
        if char == "{":
            stack.append(index)
        elif char == "}":
            if not stack:
                raise RulesPatchError("Unbalanced rules braces.")
            opening = stack.pop()
            pairs[opening] = index
    if stack:
        raise RulesPatchError("Unbalanced rules braces.")
    return pairs, depths


_SEGMENT = r"(?:[A-Za-z0-9_.()-]+|\{[A-Za-z_][A-Za-z0-9_]*(?:=\*\*)?\})"
_MATCH = re.compile(r"\bmatch\s+(?P<path>(?:/" + _SEGMENT + r")+)\s*(?P<opening>\{)")


def _layout(source: str):
    masked = _mask(source)
    pairs, depths = _braces(masked)
    services = list(re.finditer(r"\bservice\s+cloud\.firestore\s*\{", masked))
    if len(services) != 1:
        raise RulesPatchError("Expected one Cloud Firestore service block.")
    svc = services[0]
    so = svc.end() - 1
    sc = pairs[so]
    if depths[so] != 0:
        raise RulesPatchError("Unsupported nested Firestore service block.")
    # Version is intentionally checked in raw source after lexically locating it.
    version_decl = re.search(r"\brules_version\s*=", masked[:svc.start()])
    if not version_decl or not re.match(r"rules_version\s*=\s*(['\"])2\1\s*;", source[version_decl.start():]):
        raise RulesPatchError("The editor requires existing rules_version = '2'.")
    matches = []
    for found in _MATCH.finditer(masked):
        op = found.start("opening")
        matches.append(Match(found.start(), found.group("path"), op, pairs[op], depths[op]))
    raw_count = len(re.findall(r"\bmatch\s+/", masked))
    if raw_count != len(matches):
        raise RulesPatchError("Unsupported match-path syntax; review rules manually.")
    docs = [m for m in matches if re.fullmatch(r"/databases/\{[A-Za-z_][A-Za-z0-9_]*\}/documents", m.path)]
    if len(docs) != 1:
        raise RulesPatchError("Expected one database documents match block.")
    d = docs[0]
    if not (so < d.start < d.closing < sc and d.depth == 1):
        raise RulesPatchError("Documents match is not directly inside the Firestore service.")
    if any(m != d and so < m.start < sc and not (d.opening < m.start < m.closing < d.closing) for m in matches):
        raise RulesPatchError("Another service-level match may overlap the editor paths.")
    variable = re.search(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", d.path).group(1)
    return masked, matches, d, variable


def canonical_block(database_variable: str = "database") -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", database_variable):
        raise RulesPatchError("Invalid database variable.")
    block = Path(__file__).with_name("website_editor.rules").read_text(encoding="utf-8")
    return block.replace("$(database)", "$(" + database_variable + ")")


def _existing_block(source: str):
    raw_begin = "// STYVOA_WEBSITE_EDITOR_V35:BEGIN"
    raw_end = "// STYVOA_WEBSITE_EDITOR_V35:END"
    counts = source.count(raw_begin), source.count(raw_end)
    if counts == (0, 0):
        return None
    if counts != (1, 1):
        raise RulesPatchError("Incomplete or duplicated editor rules marker.")
    a, b = source.index(raw_begin), source.index(raw_end)
    if a > b:
        raise RulesPatchError("Reversed editor rules markers.")
    line_start = source.rfind("\n", 0, a) + 1
    line_end = source.find("\n", b)
    if line_end < 0:
        raise RulesPatchError("Editor block must end with a newline.")
    return line_start, line_end + 1


def _check_collisions(masked: str, matches: list[Match], docs: Match):
    for name in COLLECTIONS:
        if re.search(r"(?<![A-Za-z0-9_])" + name + r"(?![A-Za-z0-9_])", masked):
            raise RulesPatchError("Existing rules already reference " + name + "; manual review required.")
    if re.search(r"\b" + PREFIX + r"[A-Za-z0-9_]*\b", masked):
        raise RulesPatchError("Existing rules use the editor function namespace.")
    # Root wildcards can OR an independent allow with the new narrow rules.
    # Only a pure constant-deny catch-all is accepted automatically.
    for item in matches:
        if item == docs or item.depth != docs.depth + 1:
            continue
        first = item.path.lstrip("/").split("/")[0]
        if not first.startswith("{"):
            continue
        body = masked[item.opening + 1:item.closing]
        pure_deny = r"(?:\s*allow\s+(?:get|list|read|create|update|delete|write)(?:\s*,\s*(?:get|list|read|create|update|delete|write))*\s*:\s*if\s+false\s*;\s*)+"
        if not re.fullmatch(pure_deny, body):
            raise RulesPatchError("A root wildcard can independently grant access; review it before adding the editor.")


def prepare(current_source: str) -> str:
    """Return source with one additive canonical block; raise on uncertainty."""
    if "\r" in current_source:
        raise RulesPatchError("Use an LF rules source; automatic newline conversion is not permitted.")
    _, _, docs_with_block, variable = _layout(current_source)
    existing = _existing_block(current_source)
    if existing:
        a, b = existing
        if current_source[a:b] != canonical_block(variable):
            raise RulesPatchError("The installed editor block differs from this reviewed release.")
        if not (docs_with_block.opening < a < b <= docs_with_block.closing):
            raise RulesPatchError("Editor rules block is outside the documents scope.")
        stripped = current_source[:a] + current_source[b:]
        masked, matches, docs, _ = _layout(stripped)
        _check_collisions(masked, matches, docs)
        return current_source
    masked, matches, docs, variable = _layout(current_source)
    _check_collisions(masked, matches, docs)
    # Insert immediately before the closing brace. Existing bytes retain order.
    insertion = "\n" + canonical_block(variable)
    return current_source[:docs.closing] + insertion + current_source[docs.closing:]


def prepare_source(source: dict) -> dict:
    """Prepare the Rules API Source envelope; only one source file is supported."""
    if not isinstance(source, dict) or not isinstance(source.get("files"), list) or len(source["files"]) != 1:
        raise RulesPatchError("Expected exactly one active Firestore rules file.")
    item = source["files"][0]
    if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not isinstance(item.get("content"), str):
        raise RulesPatchError("Active rules file metadata is incomplete.")
    before = item["content"]
    after = prepare(before)
    return {
        "source": {"files": [{"name": item["name"], "content": after}]},
        "changed": after != before,
        "before_sha256": hashlib.sha256(before.encode()).hexdigest(),
        "after_sha256": hashlib.sha256(after.encode()).hexdigest(),
        "collections": list(COLLECTIONS),
    }


def validate_test_response(reply: dict, expected_count: int, label: str = "Website editor rules") -> None:
    """A deny caused by evaluator errors is not a successful protection test."""
    if not isinstance(reply, dict):
        raise RulesPatchError(label + " returned an invalid response.")
    if any(i.get("severity") == "ERROR" for i in reply.get("issues", [])):
        raise RulesPatchError(label + " did not compile.")
    results = reply.get("testResults")
    if not isinstance(results, list) or len(results) != expected_count:
        raise RulesPatchError(label + " result count is inconclusive.")
    for n, result in enumerate(results, 1):
        if result.get("state") != "SUCCESS" or result.get("errorPosition"):
            raise RulesPatchError(f"{label} failed or had an evaluator error at case {n}.")
        messages = " ".join(str(x) for x in result.get("debugMessages", []))
        if re.search(r"\berror\b|undefined|unable to|not found|unmocked|too many|too few", messages, re.I):
            raise RulesPatchError(f"{label} is inconclusive at case {n}.")


def compile_source(request, source: dict) -> None:
    """Read-only compiler invocation. Callback owns credentials and host limits."""
    reply = request("https://firebaserules.googleapis.com/v1/projects/styvoa:test", "POST", {"source": deepcopy(source)}, True)
    if not isinstance(reply, dict) or any(x.get("severity") == "ERROR" for x in reply.get("issues", [])):
        raise RulesPatchError("Website editor rules compilation failed.")