#!/usr/bin/env python3
"""todo-loop engine.

Manages an append-only todo.json, loads satisfaction criteria from Markdown
files, records judge verdicts, and tells the agent what to do next.

This file lives in a project's .todo-loop/ folder, next to everything else the
loop uses (prompts, templates, criteria). `init` copies the folder this file is
in into a new project. After that the project depends on nothing outside itself.

Python 3.9+, standard library only. Run `todo.py -h` for the command list.
"""

import argparse
import copy
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
STATE_DIRNAME = ".todo-loop"
# Copied by `init`; replaced by `upgrade`. Never: criteria/, config.json, project data.
UPGRADABLE = ("todo.py", "LOOP.md", "prompts", "docs", "templates")
SKIP_COPY = ("__pycache__", ".DS_Store")
PHASES = ("plan", "work", "round")
ANSWERS = ("yes", "no", "n/a")
VERDICTS = ("satisfied", "gap", "fail", "blocked")
ID_RE = re.compile(r"^T-(\d{3,})$")
SPECIAL_TARGETS = ("PLAN", "ROUND")
ENGINE_FIELDS = (
    "id", "category", "area", "description", "steps", "passes", "priority",
    "depends_on", "tags", "origin", "source", "rationale", "superseded_by",
    "blocked", "verified_by", "judged",
)
ENGINE_MUTABLE = ("passes", "priority", "depends_on", "superseded_by", "blocked", "verified_by", "judged")

DEFAULT_CONFIG = {
    "spec": "spec.md",
    "todo_file": "todo.json",
    "progress_file": "todo-progress.md",
    "template": ".todo-loop/templates/todo",
    "criteria_dir": ".todo-loop/criteria",
    "judge": {"batch_size": 1, "max_new_items": 3},
    "evolve": {"agent_criteria": "auto", "max_new_criteria_per_round": 2},
    "loop": {
        "confirm_plan": True,
        "items_per_session": 3,
        "max_rounds": 5,
        "max_total_items": 500,
        "max_plan_judgements": 3,
    },
}


class TodoError(Exception):
    """A user-facing error. Exit code 1 unless `code` says otherwise."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


def items_hash(items):
    return hashlib.sha1(json.dumps(items, sort_keys=True).encode()).hexdigest()[:12]


def successors(item):
    """Ids that replace an item: superseded_by may be one id or a list of ids."""
    value = item.get("superseded_by")
    if not value:
        return []
    return list(value) if isinstance(value, list) else [value]


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def deep_merge(base, override):
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def read_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return copy.deepcopy(default)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise TodoError("%s is not valid JSON: %s" % (path, exc))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Minimal YAML subset for criterion frontmatter
# ---------------------------------------------------------------------------

def _split_list(inner):
    parts, buf, quote = [], "", None
    for ch in inner:
        if quote:
            buf += ch
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            buf += ch
        elif ch == ",":
            parts.append(buf)
            buf = ""
        else:
            buf += ch
    if buf.strip():
        parts.append(buf)
    return parts


def parse_scalar(raw):
    value = raw.strip()
    if value == "":
        return ""
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        return [parse_scalar(part) for part in _split_list(inner)] if inner else []
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    lowered = value.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    if lowered in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def parse_block(lines):
    lines = [l.rstrip() for l in lines if l.strip() and not l.strip().startswith("#")]
    if not lines:
        return {}
    if all(l.startswith("- ") or l == "-" for l in lines):
        return [parse_scalar(l[2:]) for l in lines]
    result, i = {}, 0
    while i < len(lines):
        line = lines[i]
        if line[0] in " \t":
            raise TodoError("unexpected indentation in frontmatter: %r" % line)
        key, sep, value = line.partition(":")
        if not sep:
            raise TodoError("frontmatter line has no ':': %r" % line)
        key = key.strip()
        i += 1
        if value.strip() == "":
            block = []
            while i < len(lines) and (lines[i][0] in " \t" or lines[i].startswith("- ")):
                block.append(lines[i])
                i += 1
            if block:
                indent = min(len(b) - len(b.lstrip()) for b in block)
                result[key] = parse_block([b[indent:] for b in block])
            else:
                result[key] = None
        else:
            result[key] = parse_scalar(value)
    return result


def split_frontmatter(text):
    if not text.startswith("---"):
        return None, text
    lines = text.splitlines()
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return parse_block(lines[1:index]), "\n".join(lines[index + 1:])
    raise TodoError("frontmatter is not closed with '---'")


# ---------------------------------------------------------------------------
# Criteria
# ---------------------------------------------------------------------------

QUESTION_RE = re.compile(
    r"^\s*[-*]\s+(?:\[(?P<qid>[GQ]\d+)\]\s*)?(?:\((?P<sev>must|should|could)\)\s*)?(?P<text>\S.*?)\s*$"
)
SCOPE_KEYS = ("categories", "areas", "tags", "phases")
TRAILING_SEV_RE = re.compile(r"\s*\((must|should|could)\)\s*$")


def _entry(match):
    """qid, severity and text of a list line; a severity may also come at the end of the line."""
    qid, sev, text = match.group("qid"), match.group("sev"), match.group("text")
    trailing = TRAILING_SEV_RE.search(text)
    if trailing and text[:trailing.start()].strip():
        sev = sev or trailing.group(1)
        text = text[:trailing.start()].strip()
    return qid, sev, text


def parse_criterion(path, text=None, default_origin="user", folder_area=None):
    """Parse a criterion file. Only the Gates/Questions lists are required.

    Missing frontmatter keys get defaults: id from the file name, title from the
    first '# ' heading, origin from the folder (default or user), status active,
    version 1. Entries without [G1]/[Q1] ids are numbered in order.
    A file without '## Gates' or '## Questions' is a plain note: every top-level
    bullet is a should-question, or a gate if it is marked (must).
    Without a frontmatter scope, a file in a subfolder applies to that area.
    """
    path = Path(path)
    text = path.read_text(encoding="utf-8") if text is None else text
    meta, body = split_frontmatter(text)
    meta = meta or {}
    errors = []
    heading = re.search(r"^#\s+(.+?)\s*$", body, re.M)
    cid = str(meta.get("id") or re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-"))
    title = meta.get("title") or (heading.group(1) if heading else cid)
    origin = meta.get("origin") or default_origin
    status = meta.get("status") or "active"
    version = meta.get("version", 1)
    if origin not in ("default", "user", "agent"):
        errors.append("origin must be default, user or agent")
    if status not in ("active", "proposed", "retired"):
        errors.append("status must be active, proposed or retired")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        errors.append("version must be an integer >= 1")
        version = 1
    scope = meta.get("scope") or {}
    if "scope" not in meta and folder_area:
        scope = {"areas": [folder_area]}
    if not isinstance(scope, dict):
        errors.append("scope must be a mapping")
        scope = {}
    for key, value in scope.items():
        if key not in SCOPE_KEYS:
            errors.append("unknown scope key '%s'" % key)
        elif not isinstance(value, list):
            errors.append("scope.%s must be a list, like [a, b]" % key)
    for phase in scope.get("phases") or []:
        if phase not in PHASES:
            errors.append("unknown phase '%s'" % phase)

    gates, questions, section = [], [], None
    plain = not re.search(r"^##\s+(gates|questions)\s*$", body, re.M | re.I)
    if plain:
        for line in body.splitlines():
            match = QUESTION_RE.match(line) if re.match(r"^[-*]\s", line) else None
            if match:
                qid, sev, qtext = _entry(match)
                if sev == "must" or (qid or "").startswith("G"):
                    gates.append({"id": qid, "severity": "must", "text": qtext})
                else:
                    questions.append({"id": qid, "severity": sev or "should", "text": qtext})
    for line in ([] if plain else body.splitlines()):
        title_match = re.match(r"^##\s+(.+?)\s*$", line)
        if title_match:
            name = title_match.group(1).strip().lower()
            section = name if name in ("gates", "questions") else None
            continue
        match = QUESTION_RE.match(line)
        if not match or section is None:
            continue
        qid, sev, qtext = _entry(match)
        if section == "gates":
            if qid and not qid.startswith("G"):
                errors.append("%s is under Gates; gate ids start with G" % qid)
            if sev not in (None, "must"):
                errors.append("%s: gates are always 'must'" % (qid or qtext[:30]))
            gates.append({"id": qid, "severity": "must", "text": qtext})
        else:
            if qid and not qid.startswith("Q"):
                errors.append("%s is under Questions; question ids start with Q" % qid)
            if sev == "must":
                errors.append("%s: a 'must' question belongs under Gates" % (qid or qtext[:30]))
            questions.append({"id": qid, "severity": sev or "should", "text": qtext})
    for prefix, entries in (("G", gates), ("Q", questions)):
        used = {e["id"] for e in entries if e["id"]}
        number = 0
        for entry in entries:
            if not entry["id"]:
                number += 1
                while "%s%d" % (prefix, number) in used:
                    number += 1
                entry["id"] = "%s%d" % (prefix, number)
                used.add(entry["id"])
    ids = [q["id"] for q in gates + questions]
    duplicates = sorted({x for x in ids if ids.count(x) > 1})
    if duplicates:
        errors.append("duplicate question ids: %s" % ", ".join(duplicates))
    if not ids:
        errors.append("no checks found: write bullet lines, or lists under '## Gates' / '## Questions'")
    if errors:
        raise TodoError("%s: %s" % (path, "; ".join(errors)))
    scope = {k: list(scope.get(k) or []) for k in SCOPE_KEYS}
    digest = hashlib.sha1(json.dumps([scope, gates, questions], sort_keys=True).encode()).hexdigest()[:8]
    return {
        "id": cid,
        "title": title,
        "scope": scope,
        "origin": origin,
        "status": status,
        "version": version,
        "explicit_version": "version" in meta,
        "plain": plain,
        "revision": "%d:%s" % (version, digest),
        "source": meta.get("source") or "",
        "path": str(path),
        "gates": gates,
        "questions": questions,
        "body": body.strip(),
    }


def criterion_files(directory):
    directory = Path(directory)
    if not directory.is_dir():
        return []
    files = []
    for path in sorted(directory.rglob("*.md")):
        if path.name.lower() == "readme.md" or path.name.startswith("_"):
            continue
        files.append(path)
    return files


def area_matches(scope_area, item_area):
    scope_area = (scope_area or "").strip("/")
    item_area = (item_area or "").strip("/")
    return item_area == scope_area or item_area.startswith(scope_area + "/")


def criterion_applies(criterion, phase, item=None):
    scope = criterion["scope"]
    phases = scope["phases"] or ["work"]
    if phase not in phases:
        return False
    if phase != "work" or item is None:
        return True
    if scope["categories"] and item.get("category") not in scope["categories"]:
        return False
    if scope["areas"] and not any(area_matches(a, item.get("area")) for a in scope["areas"]):
        return False
    if scope["tags"] and not set(scope["tags"]) & set(item.get("tags") or []):
        return False
    return True


# ---------------------------------------------------------------------------
# Mini JSON Schema validator
# ---------------------------------------------------------------------------

def _type_ok(value, name):
    if name == "string":
        return isinstance(value, str)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "array":
        return isinstance(value, list)
    if name == "object":
        return isinstance(value, dict)
    if name == "null":
        return value is None
    return True


def schema_errors(value, schema, path="$"):
    errors = []
    expected = schema.get("type")
    if expected:
        names = expected if isinstance(expected, list) else [expected]
        if not any(_type_ok(value, n) for n in names):
            return ["%s: expected %s" % (path, " or ".join(names))]
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: must be one of %s" % (path, schema["enum"]))
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append("%s: %r does not match %s" % (path, value, schema["pattern"]))
        if len(value) < schema.get("minLength", 0):
            errors.append("%s: too short" % path)
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append("%s: needs at least %d entries" % (path, schema["minItems"]))
        if "items" in schema:
            for index, entry in enumerate(value):
                errors += schema_errors(entry, schema["items"], "%s[%d]" % (path, index))
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append("%s: missing '%s'" % (path, key))
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for key, entry in value.items():
            if key in props:
                errors += schema_errors(entry, props[key], "%s.%s" % (path, key))
            elif extra is False:
                errors.append("%s: unknown field '%s'" % (path, key))
            elif isinstance(extra, dict):
                errors += schema_errors(entry, extra, "%s.%s" % (path, key))
    return errors


# ---------------------------------------------------------------------------
# Project
# ---------------------------------------------------------------------------

class Project:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.state_dir = self.root / STATE_DIRNAME
        self.config = deep_merge(DEFAULT_CONFIG, read_json(self.state_dir / "config.json", {}))
        self._criteria = None
        self._schema = None
        self.criteria_errors = []

    # paths ---------------------------------------------------------------
    def resolve(self, raw):
        path = Path(os.path.expanduser(str(raw)))
        return path if path.is_absolute() else self.root / path

    @property
    def engine_command(self):
        """How to run this project's engine from the project root."""
        return "python3 %s" % self.rel(self.state_dir / "todo.py")

    def prompt_text(self, *parts):
        path = self.state_dir.joinpath("prompts", *parts)
        if not path.exists():
            raise TodoError("missing %s: copy it from the todo-loop scaffold or run `upgrade`"
                            % self.rel(path))
        return path.read_text(encoding="utf-8")

    @property
    def todo_path(self):
        return self.resolve(self.config["todo_file"])

    @property
    def state_path(self):
        return self.state_dir / "state.json"

    @property
    def judgements_dir(self):
        return self.state_dir / "judgements"

    def rel(self, path):
        try:
            return str(Path(path).resolve().relative_to(self.root))
        except ValueError:
            return str(path)

    # template ------------------------------------------------------------
    @property
    def schema(self):
        if self._schema is None:
            template = self.resolve(self.config["template"])
            schema_path = template / "schema.json" if template.is_dir() else template
            schema = read_json(schema_path)
            if schema is None:
                raise TodoError("template schema not found: %s" % schema_path)
            item_schema = schema.get("items", {})
            missing = [f for f in ENGINE_FIELDS if f not in item_schema.get("properties", {})]
            if missing:
                raise TodoError("template %s lacks engine fields: %s" % (schema_path, ", ".join(missing)))
            self._schema = schema
        return self._schema

    @property
    def item_schema(self):
        return self.schema["items"]

    @property
    def mutable_fields(self):
        return tuple(self.item_schema.get("x-mutable", ENGINE_MUTABLE))

    # items ---------------------------------------------------------------
    def load_items(self):
        items = read_json(self.todo_path, [])
        if not isinstance(items, list):
            raise TodoError("%s must contain a JSON array" % self.todo_path)
        return items

    def save_items(self, items):
        errors = self.validate_items(items)
        if errors:
            raise TodoError("refusing to save invalid todo file:\n  " + "\n  ".join(errors))
        write_json(self.todo_path, items)

    def validate_items(self, items):
        errors = schema_errors(items, self.schema)
        ids = [item.get("id") for item in items if isinstance(item, dict)]
        seen = set()
        for item_id in ids:
            if item_id in seen:
                errors.append("duplicate id %s" % item_id)
            seen.add(item_id)
        for item in items:
            if not isinstance(item, dict):
                continue
            item_id = item.get("id")
            for target in successors(item):
                if target not in seen or target == item_id:
                    errors.append("%s: superseded_by %s is not another existing item" % (item_id, target))
            for dep in item.get("depends_on") or []:
                if dep not in seen or dep == item_id:
                    errors.append("%s: depends_on %s is not another existing item" % (item_id, dep))
        errors += self._cycle_errors(items)
        return errors

    @staticmethod
    def _cycle_errors(items):
        graph = {i.get("id"): list(i.get("depends_on") or []) for i in items if isinstance(i, dict)}
        state, errors = {}, []

        def visit(node, trail):
            if state.get(node) == "done":
                return
            if state.get(node) == "open":
                errors.append("dependency cycle: %s" % " -> ".join(trail + [node]))
                return
            state[node] = "open"
            for dep in graph.get(node, []):
                if dep in graph:
                    visit(dep, trail + [node])
            state[node] = "done"

        for node in graph:
            visit(node, [])
        return errors

    def new_item(self, data, items):
        if not isinstance(data, dict):
            raise TodoError("an item must be a JSON object")
        forbidden = [k for k in ("id", "passes", "judged", "superseded_by", "blocked") if k in data]
        if forbidden:
            raise TodoError("new items cannot set: %s" % ", ".join(forbidden))
        item = {}
        for key, prop in self.item_schema.get("properties", {}).items():
            if "default" in prop:
                item[key] = copy.deepcopy(prop["default"])
        item.update(copy.deepcopy(data))
        numbers = [int(ID_RE.match(i["id"]).group(1)) for i in items if ID_RE.match(i.get("id", ""))]
        item["id"] = "T-%03d" % (max(numbers, default=0) + 1)
        item["passes"] = False
        if "priority" not in data:
            item["priority"] = max([i.get("priority", 0) for i in items], default=0) + 1
        order = list(self.item_schema.get("properties", {}))
        return {k: item[k] for k in sorted(item, key=lambda k: order.index(k) if k in order else len(order))}

    # state ---------------------------------------------------------------
    def load_state(self):
        state = read_json(self.state_path, {}) or {}
        state.setdefault("plan", None)
        state.setdefault("rounds", [])
        state.setdefault("criteria_log", [])
        state.setdefault("planned_criteria", {})
        return state

    def save_state(self, state):
        write_json(self.state_path, state)

    # criteria ------------------------------------------------------------
    @property
    def criteria_dir(self):
        """The project's criteria folder: the only place criteria are read from and written to."""
        return self.resolve(self.config["criteria_dir"])

    def all_criteria(self):
        """Every criterion file in the criteria folder, by id."""
        if self._criteria is None:
            found, self.criteria_errors = {}, []
            directory = self.criteria_dir
            for path in criterion_files(directory):
                folder = path.parent.relative_to(directory).as_posix()
                try:
                    criterion = parse_criterion(path, folder_area=None if folder == "." else folder)
                except TodoError as exc:
                    self.criteria_errors.append("skipped %s" % exc)
                    continue
                if criterion["id"] in found:
                    self.criteria_errors.append("skipped %s: id %s is already used by %s" % (
                        self.rel(path), criterion["id"], self.rel(found[criterion["id"]]["path"])))
                    continue
                found[criterion["id"]] = criterion
            self._criteria = found
        return self._criteria

    def active_criteria(self):
        return [c for c in self.all_criteria().values() if c["status"] == "active"]

    def criteria_for(self, target, items=None):
        if target == "PLAN":
            phase, item = "plan", None
        elif target == "ROUND":
            phase, item = "round", None
        else:
            phase, item = "work", self.find(items if items is not None else self.load_items(), target)
        return [c for c in self.active_criteria() if criterion_applies(c, phase, item)]

    def unplanned_criteria(self, state):
        """Criteria added or changed after the plan was judged."""
        planned = state.get("planned_criteria") or {}
        return [c for c in self.active_criteria() if planned.get(c["id"]) != c["revision"]]

    def fingerprint(self, phase=None):
        pairs = sorted(
            "%s@%s" % (c["id"], c["revision"])
            for c in self.active_criteria()
            if phase is None or phase in (c["scope"]["phases"] or ["work"])
        )
        return hashlib.sha1("\n".join(pairs).encode()).hexdigest()[:12]

    # queries -------------------------------------------------------------
    @staticmethod
    def find(items, item_id):
        for item in items:
            if item.get("id") == item_id:
                return item
        raise TodoError("no item with id %s" % item_id)

    @staticmethod
    def active(items):
        return [i for i in items if not i.get("superseded_by")]

    def done(self, items, item_id, seen=None):
        """An item is done when it passes, or when every item that supersedes it is done."""
        seen = set() if seen is None else seen
        if item_id in seen:
            return False
        seen.add(item_id)
        item = self.find(items, item_id)
        following = successors(item)
        if not following:
            return bool(item.get("passes"))
        return all(self.done(items, nxt, seen) for nxt in following)

    def is_stale(self, item, items):
        judged = item.get("judged")
        if not item.get("passes") or not judged or judged.get("verdict") not in ("satisfied", "gap"):
            return False
        recorded = judged.get("criteria") or {}
        for criterion in self.criteria_for(item["id"], items):
            seen = recorded.get(criterion["id"])
            if seen is None:
                return True
            if isinstance(seen, int) and not isinstance(seen, bool):
                if seen < criterion["version"]:
                    return True
            elif seen != criterion["revision"]:
                return True
        return False

    def classify(self, items):
        groups = {"superseded": [], "passing": [], "awaiting": [], "stale": [],
                  "failing": [], "blocked": [], "waiting": [], "ready": []}
        for item in items:
            if item.get("superseded_by"):
                groups["superseded"].append(item)
                continue
            if item.get("passes"):
                groups["passing"].append(item)
                if not item.get("judged"):
                    groups["awaiting"].append(item)
                elif self.is_stale(item, items):
                    groups["stale"].append(item)
                continue
            groups["failing"].append(item)
            if item.get("blocked"):
                groups["blocked"].append(item)
            elif all(self.done(items, d) for d in item.get("depends_on") or []):
                groups["ready"].append(item)
            else:
                groups["waiting"].append(item)
        groups["ready"].sort(key=lambda i: (i.get("priority", 0), items.index(i)))
        return groups

    def next_action(self):
        items = self.load_items()
        state = self.load_state()
        loop = self.config["loop"]
        if not items:
            return {"action": "plan", "reason": "todo file is empty",
                    "spec": self.config["spec"]}
        plan = state.get("plan")
        plan_runs = (plan or {}).get("runs", 0)
        if not plan:
            return {"action": "judge", "target": "PLAN", "reason": "plan not judged yet"}
        if plan.get("verdict") == "fail":
            if plan_runs >= loop["max_plan_judgements"]:
                return {"action": "escalate", "reason": "plan failed judgement %d times" % plan_runs}
            if plan.get("todo_hash") == items_hash(items) and plan.get("unaddressed", True):
                return {"action": "revise-plan", "report": plan.get("file"),
                        "failed_gates": plan.get("unaddressed") if isinstance(plan.get("unaddressed"), list) else [],
                        "reason": "plan failed its judgement; fix the failed gates in the todo file"}
            return {"action": "judge", "target": "PLAN",
                    "reason": "plan was revised (or the judge's items cover every failed gate); judge it again"}
        if plan.get("open_gaps") and not plan.get("confirmed") and plan.get("todo_hash") == items_hash(items):
            return {"action": "revise-plan", "report": plan.get("file"), "open_gaps": plan["open_gaps"],
                    "reason": "the plan judgement found gaps that no proposed item closes; fix them in the "
                              "todo file (mark --depends-on/--priority, add or supersede items), or show them "
                              "to the user at confirm-plan"}
        if loop.get("confirm_plan", True) and not plan.get("confirmed"):
            return {"action": "confirm-plan", "reason": "show the plan summary to the user and ask for approval"}
        unplanned = self.unplanned_criteria(state)
        if unplanned:
            return {"action": "plan-criterion", "criteria": [c["id"] for c in unplanned],
                    "reason": "new or changed criteria; add items for work they need, then run criterion-planned"}

        groups = self.classify(items)
        batch = self.config["judge"]["batch_size"]
        if groups["stale"]:
            return {"action": "judge", "targets": [i["id"] for i in groups["stale"]],
                    "reason": "criteria changed after these items were judged"}
        if groups["awaiting"] and (len(groups["awaiting"]) >= batch or not groups["ready"]):
            return {"action": "judge", "targets": [i["id"] for i in groups["awaiting"]],
                    "reason": "items passed self-verification and wait for the judge"}
        if groups["ready"]:
            item = groups["ready"][0]
            return {"action": "work", "target": item["id"], "description": item["description"],
                    "reason": "highest priority ready item"}
        if groups["failing"]:
            return {"action": "blocked",
                    "blocked": [{"id": i["id"], "reason": i["blocked"]} for i in groups["blocked"]],
                    "waiting": [i["id"] for i in groups["waiting"]],
                    "reason": "open items exist but none can start; ask the user"}

        rounds = state["rounds"]
        fingerprint = self.fingerprint()
        if rounds:
            last = rounds[-1]
            unchanged = last.get("fingerprint") == fingerprint and last.get("item_count") == len(items)
            if unchanged and last.get("new_items", 0) == 0:
                if last.get("verdict") in ("satisfied", "gap"):
                    return {"action": "done", "round": last["n"],
                            "reason": "all active items pass and the last round added nothing"}
                return {"action": "escalate", "round": last["n"],
                        "reason": "the last round failed a gate but proposed no items"}
            if len(rounds) >= loop["max_rounds"]:
                return {"action": "limit", "reason": "max_rounds (%d) reached" % loop["max_rounds"]}
        return {"action": "judge", "target": "ROUND", "round": len(rounds) + 1,
                "reason": "all active items pass; judge the whole product"}

    def status(self):
        items = self.load_items()
        state = self.load_state()
        groups = self.classify(items)
        criteria = self.active_criteria()
        origins = {}
        for c in criteria:
            origins[c["origin"]] = origins.get(c["origin"], 0) + 1
        areas = {}
        for item in self.active(items):
            key = item.get("area") or "(none)"
            entry = areas.setdefault(key, [0, 0])
            entry[1] += 1
            entry[0] += 1 if item.get("passes") else 0
        return {
            "root": str(self.root),
            "items": {
                "total": len(items),
                "active": len(items) - len(groups["superseded"]),
                "superseded": len(groups["superseded"]),
                "passing": len(groups["passing"]),
                "awaiting_judge": len(groups["awaiting"]),
                "stale": len(groups["stale"]),
                "failing": len(groups["failing"]),
                "blocked": len(groups["blocked"]),
                "waiting_on_deps": len(groups["waiting"]),
            },
            "areas": {k: "%d/%d" % tuple(v) for k, v in sorted(areas.items())},
            "criteria": {"active": len(criteria), "by_origin": origins, "fingerprint": self.fingerprint()},
            "plan": state.get("plan"),
            "rounds": state["rounds"],
            "next": self.next_action(),
        }


# ---------------------------------------------------------------------------
# Judgements
# ---------------------------------------------------------------------------

def load_verdicts(path):
    data = read_json(path)
    if data is None:
        raise TodoError("verdict file not found: %s" % path)
    return data if isinstance(data, list) else [data]


def check_verdict(verdict, criteria):
    """Return (answers_by_criterion, errors, warnings)."""
    errors, warnings = [], []
    by_id = {c["id"]: c for c in criteria}
    answers = {}
    for entry in verdict.get("criteria") or []:
        cid = entry.get("id")
        if cid not in by_id:
            errors.append("criterion %r does not apply to this target" % cid)
            continue
        known = {q["id"] for q in by_id[cid]["gates"] + by_id[cid]["questions"]}
        bucket = answers.setdefault(cid, {})
        for answer in entry.get("answers") or []:
            qid, value = answer.get("q"), answer.get("answer")
            if qid not in known:
                errors.append("%s: unknown question %r" % (cid, qid))
            elif value not in ANSWERS:
                errors.append("%s#%s: answer must be yes, no or n/a" % (cid, qid))
            else:
                bucket[qid] = answer
    for criterion in criteria:
        bucket = answers.get(criterion["id"], {})
        for gate in criterion["gates"]:
            if gate["id"] not in bucket:
                errors.append("%s#%s: gate not answered" % (criterion["id"], gate["id"]))
            elif bucket[gate["id"]]["answer"] == "no" and not bucket[gate["id"]].get("evidence"):
                errors.append("%s#%s: a failed gate needs evidence" % (criterion["id"], gate["id"]))
        for question in criterion["questions"]:
            if question["id"] not in bucket:
                warnings.append("%s#%s: question not answered" % (criterion["id"], question["id"]))
    return answers, errors, warnings


def covering_items(project, items, target, answer):
    """Open items, other than the target, that the evidence of a `no` answer names."""
    if target in SPECIAL_TARGETS:
        return []
    known = {i.get("id") for i in items}
    named = set(re.findall(r"T-\d{3,}", answer.get("evidence") or "")) & known
    return sorted(i for i in named if i != target and not project.done(items, i))


def compute_verdict(verdict, criteria, answers, covered=()):
    """covered holds "criterion#question" keys whose `no` an open item already works on."""
    if verdict.get("blocked"):
        return "blocked"
    failed_gate = any(
        answers.get(c["id"], {}).get(g["id"], {}).get("answer") == "no"
        for c in criteria for g in c["gates"]
    )
    if failed_gate:
        return "fail"
    open_should = any(
        answers.get(c["id"], {}).get(q["id"], {}).get("answer") == "no"
        and "%s#%s" % (c["id"], q["id"]) not in covered
        for c in criteria for q in c["questions"] if q["severity"] == "should"
    )
    return "gap" if open_should else "satisfied"


def render_judgement(target, verdict_name, verdict, criteria, answers, added, overflow, warnings,
                     covered=None):
    covered = covered or {}
    lines = ["# Judgement: %s" % target, "",
             "- Verdict: **%s**" % verdict_name,
             "- At: %s" % now_iso()]
    if verdict.get("blocked"):
        lines.append("- Blocked: %s" % verdict["blocked"])
    if verdict.get("summary"):
        lines += ["", verdict["summary"]]
    findings = []
    for criterion in criteria:
        for q in criterion["gates"] + criterion["questions"]:
            answer = answers.get(criterion["id"], {}).get(q["id"], {})
            if answer.get("answer") == "no" and q["severity"] != "could":
                kind = "FAILED GATE" if q["severity"] == "must" else "gap"
                key = "%s#%s" % (criterion["id"], q["id"])
                if q["severity"] == "should" and covered.get(key):
                    kind = "gap (covered by %s)" % ", ".join(covered[key])
                findings.append("- %s %s#%s — %s\n  - evidence: %s" % (
                    kind, criterion["id"], q["id"], q["text"], answer.get("evidence", "")))
    if findings:
        lines += ["", "## Findings", ""] + findings
    for criterion in criteria:
        lines += ["", "## %s@%s — %s" % (criterion["id"], criterion["version"], criterion["title"]), ""]
        bucket = answers.get(criterion["id"], {})
        for q in criterion["gates"] + criterion["questions"]:
            answer = bucket.get(q["id"], {})
            label = answer.get("answer", "unanswered")
            lines.append("- [%s] (%s) **%s** — %s" % (q["id"], q["severity"], label, q["text"]))
            if answer.get("evidence"):
                lines.append("  - evidence: %s" % answer["evidence"])
    if added:
        lines += ["", "## Items added", ""] + ["- %s: %s" % (i["id"], i["description"]) for i in added]
    if overflow:
        lines += ["", "## Proposed items not added (cap reached)", ""]
        lines += ["- %s" % (p.get("description") or json.dumps(p, ensure_ascii=False)) for p in overflow]
    if verdict.get("criteria_proposals"):
        lines += ["", "## Criteria proposals", ""]
        for p in verdict["criteria_proposals"]:
            lines.append("- %s" % json.dumps(p, ensure_ascii=False))
    if warnings:
        lines += ["", "## Warnings", ""] + ["- %s" % w for w in warnings]
    lines += ["", "## Raw verdict", "", "```json", json.dumps(verdict, indent=2, ensure_ascii=False), "```", ""]
    return "\n".join(lines)


def record_judgement(project, target, verdict, dry_run=False):
    items = project.load_items()
    state = project.load_state()
    criteria = project.criteria_for(target, items)
    answers, errors, warnings = check_verdict(verdict, criteria)
    if verdict.get("target") not in (None, target):
        errors.append("verdict is for %s, not %s" % (verdict.get("target"), target))
    if target not in SPECIAL_TARGETS:
        item = project.find(items, target)
        if successors(item):
            errors.append("%s is superseded by %s" % (target, ", ".join(successors(item))))
        elif not item.get("passes"):
            errors.append("%s is not self-verified; run `mark %s --passes true --evidence ...` first"
                          % (target, target))
    if errors:
        raise TodoError("invalid verdict for %s:\n  %s" % (target, "\n  ".join(errors)))
    known_ids = {i.get("id") for i in items}
    covered = {}
    for cid, bucket in answers.items():
        for qid, answer in bucket.items():
            ids = covering_items(project, items, target, answer) if answer.get("answer") == "no" else []
            if ids:
                covered["%s#%s" % (cid, qid)] = ids
    verdict_name = compute_verdict(verdict, criteria, answers, covered)
    if verdict_name == "gap" and not verdict.get("proposed_items"):
        warnings.append("verdict is 'gap' but no items were proposed; the gaps are only recorded in the report")

    proposals = list(verdict.get("proposed_items") or [])
    cap = project.config["judge"]["max_new_items"] if target not in SPECIAL_TARGETS else len(proposals)
    limit = project.config["loop"]["max_total_items"]
    room = max(0, limit - len(items))
    take = proposals[:min(cap, room)]
    overflow = proposals[len(take):]
    added = []
    round_no = len(state["rounds"]) + 1 if target == "ROUND" else len(state["rounds"])
    for proposal in take:
        proposal = {k: v for k, v in dict(proposal).items()
                    if k not in ("id", "passes", "judged", "superseded_by", "blocked")}
        if "priority" not in proposal:
            pool = items + added
            base = project.find(items, target).get("priority", 0) if target not in SPECIAL_TARGETS else None
            deps = [project.find(pool, d).get("priority", 0) for d in proposal.get("depends_on") or []
                    if any(i.get("id") == d for i in pool)]
            if deps:
                proposal["priority"] = max([max(deps) + 1] + ([base] if base is not None else []))
            elif base is not None:
                proposal["priority"] = base
        if not str(proposal.get("origin", "")).startswith(("lens:", "round:")):
            proposal["origin"] = "round:%d" % round_no if target == "ROUND" else "lens:%s" % target
        new = project.new_item(proposal, items + added)
        added.append(new)
    items = items + added

    project.judgements_dir.mkdir(parents=True, exist_ok=True)
    seq = len(list(project.judgements_dir.glob("%s.*.md" % target))) + 1
    report_path = project.judgements_dir / ("%s.%d.md" % (target, seq))
    for new in added:
        if not new.get("source"):
            new["source"] = project.rel(report_path)
    record = {
        "verdict": verdict_name,
        "criteria": {c["id"]: c["revision"] for c in criteria},
        "round": round_no,
        "at": now_iso(),
        "file": project.rel(report_path),
    }

    if target == "PLAN":
        previous = state.get("plan") or {}
        proposed_for = {str(p.get("origin", ""))[len("lens:"):] for p in take}

        def open_answers(kind):
            return sorted("%s#%s" % (c["id"], q["id"]) for c in criteria for q in c[kind]
                          if answers.get(c["id"], {}).get(q["id"], {}).get("answer") == "no"
                          and (kind == "gates" or q["severity"] == "should")
                          and "%s#%s" % (c["id"], q["id"]) not in proposed_for)
        state["planned_criteria"] = {c["id"]: c["revision"] for c in project.active_criteria()}
        state["plan"] = dict(record, runs=previous.get("runs", 0) + 1, todo_hash=items_hash(items),
                             unaddressed=open_answers("gates"), open_gaps=open_answers("questions"),
                             confirmed=previous.get("confirmed", False) if verdict_name != "fail" else False)
    elif target == "ROUND":
        state["rounds"].append(dict(record, n=round_no, new_items=len(added),
                                    fingerprint=project.fingerprint(), item_count=len(items)))
    else:
        item = project.find(items, target)
        item["judged"] = record
        if verdict_name == "blocked":
            item["passes"] = False
            item["blocked"] = verdict["blocked"]
        else:
            item["passes"] = verdict_name in ("satisfied", "gap")

    result = {
        "target": target, "verdict": verdict_name, "report": project.rel(report_path),
        "added": [i["id"] for i in added], "overflow": len(overflow),
        "criteria_proposals": verdict.get("criteria_proposals") or [], "warnings": warnings,
    }
    if covered:
        result["covered"] = covered
    report = render_judgement(target, verdict_name, verdict, criteria, answers, added, overflow, warnings,
                              covered)
    entry = {"target": target, "verdict": verdict_name, "at": record["at"], "file": record["file"],
             "added": result["added"],
             "no": sorted("%s#%s" % (cid, qid) for cid, bucket in answers.items()
                          for qid, a in bucket.items() if a.get("answer") == "no"),
             "refs": {"%s#%s" % (cid, qid): sorted(set(re.findall(r"T-\d{3,}", a.get("evidence") or "")) & known_ids)
                      for cid, bucket in answers.items() for qid, a in bucket.items()
                      if a.get("answer") == "no" and re.search(r"T-\d{3,}", a.get("evidence") or "")}}
    if target not in SPECIAL_TARGETS:
        item = project.find(items, target)
        entry.update(area=item.get("area", ""), category=item.get("category", ""))
    line = json.dumps(entry, ensure_ascii=False) + "\n"
    json.dumps(result)
    if dry_run:
        return result
    report_path.write_text(report, encoding="utf-8")
    project.save_items(items)
    project.save_state(state)
    with open(project.judgements_dir / "index.jsonl", "a", encoding="utf-8") as handle:
        handle.write(line)
    return result


def _demote(body, levels=2):
    return re.sub(r"^(#+)", lambda m: "#" * min(6, len(m.group(1)) + levels), body, flags=re.M)


def criterion_brief(criterion):
    """Prose of a criterion for the judge, with every gate and question numbered."""
    kept, skip = [], False
    for line in criterion["body"].splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            skip = heading.group(1).strip().lower() in ("gates", "questions", "changelog")
            if skip:
                continue
        if skip or (criterion.get("plain") and re.match(r"^[-*]\s", line)):
            continue
        if criterion.get("plain") and re.match(r"^#\s", line):
            continue
        kept.append(line)
    text = "\n".join(kept)
    split = re.search(r"^##\s", text, re.M)
    intro, rest = (text[:split.start()], text[split.start():]) if split else (text, "")
    tidy = lambda chunk: re.sub(r"\n{3,}", "\n\n", _demote(chunk)).strip()
    parts = [tidy(intro)] if tidy(intro) else []
    if criterion["gates"]:
        parts.append("Gates (a `no` fails the target):\n" + "\n".join(
            "- [%s] %s" % (g["id"], g["text"]) for g in criterion["gates"]))
    if criterion["questions"]:
        parts.append("Questions:\n" + "\n".join(
            "- [%s] (%s) %s" % (q["id"], q["severity"], q["text"]) for q in criterion["questions"]))
    if tidy(rest):
        parts.append(tidy(rest))
    return "\n\n".join(parts)


def previous_judgements(project, target):
    path = project.judgements_dir / "index.jsonl"
    if not path.exists():
        return []
    entries = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [e for e in entries if e.get("target") == target]


def verdict_skeleton(target, criteria):
    """A compact JSON skeleton: one line per answer."""
    lines = ["{", '  "target": "%s",' % target,
             '  "summary": "what you checked and what you found, in one paragraph",',
             '  "blocked": null,', '  "criteria": [']
    for ci, criterion in enumerate(criteria):
        lines.append('    {"id": "%s", "answers": [' % criterion["id"])
        questions = criterion["gates"] + criterion["questions"]
        for qi, q in enumerate(questions):
            comma = "," if qi < len(questions) - 1 else ""
            lines.append('      {"q": "%s", "answer": "yes|no|n/a", "evidence": "..."}%s' % (q["id"], comma))
        lines.append("    ]}%s" % ("," if ci < len(criteria) - 1 else ""))
    lines += ["  ],",
              '  "proposed_items": [',
              '    {"category": "functional|style|infra|docs", "area": "...", "description": "one observable behavior",',
              '     "steps": ["Step 1: ...", "Step 2: check ..."], "depends_on": [],',
              '     "origin": "lens:<criterion-id>#<question-id>", "rationale": "the evidence of the gap"}',
              "  ],",
              '  "criteria_proposals": [',
              '    {"criterion": "<existing or new id>", "change": "add-question|add-gate|new-criterion",',
              '     "text": "...", "scope": {"areas": []}, "rationale": "why it matters here"}',
              "  ]", "}"]
    return "\n".join(lines)


SLOT_RE = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")


def render_template(text, values, name):
    """Fill {{slot}} placeholders. An unknown slot is an error, so a typo in a prompt is caught.
    HTML comments in the template are notes for the people who edit it; they are removed."""
    text = re.sub(r"<!--.*?-->[ \t]*\n?", "", text, flags=re.S)
    unknown = sorted({m.group(1) for m in SLOT_RE.finditer(text)} - set(values))
    if unknown:
        raise TodoError("%s: unknown slot(s) %s; known: %s" % (
            name, ", ".join("{{%s}}" % u for u in unknown), ", ".join(sorted(values))))
    return SLOT_RE.sub(lambda m: str(values[m.group(1)]), text)


def judge_prompt(project, target):
    """The judge brief: prompts/brief/judge.md with the target part from item.md, plan.md or round.md."""
    items = project.load_items()
    state = project.load_state()
    criteria = project.criteria_for(target, items)
    cap = project.config["judge"]["max_new_items"]
    values = {
        "root": str(project.root),
        "spec": project.config["spec"],
        "progress_file": project.config["progress_file"],
        "todo_file": project.rel(project.todo_path),
        "engine": project.engine_command,
        "inbox": project.rel(project.judgements_dir / "inbox" / ("%s.json" % target)),
        "max_new_items": cap,
        "round": len(state["rounds"]) + 1,
        "id": target,
        "item_json": "",
    }
    if target == "PLAN":
        part, values["proposal_limit"] = "plan.md", "Propose every missing item. Put the most valuable first."
    elif target == "ROUND":
        part, values["proposal_limit"] = "round.md", "Propose every missing item. Put the most valuable first."
    else:
        part = "item.md"
        values["proposal_limit"] = "Propose at most %d items. Put the most valuable first." % cap
        item = project.find(items, target)
        shown = {k: v for k, v in item.items() if v not in (None, "", [], {}) and k != "judged"}
        values["item_json"] = json.dumps(shown, indent=2, ensure_ascii=False)
    earlier = previous_judgements(project, target)
    values["earlier"] = "\n".join(
        ["Earlier judgements of this target (read them; check that their findings are fixed):"] +
        ["- `%s`: %s%s" % (e["file"], e["verdict"], "; no: " + ", ".join(e["no"]) if e.get("no") else "")
         for e in earlier[-3:]]) if earlier else ""
    values["criteria"] = "\n\n".join(
        "### %s@%s — %s\n\n%s" % (c["id"], c["version"], c["title"], criterion_brief(c)) for c in criteria)
    values["skeleton"] = verdict_skeleton(target, criteria)
    values["target"] = render_template(project.prompt_text("brief", part), values, "prompts/brief/" + part).strip()
    text = render_template(project.prompt_text("brief", "judge.md"), values, "prompts/brief/judge.md")
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


# ---------------------------------------------------------------------------
# Append-only check
# ---------------------------------------------------------------------------

def git(project, *args):
    proc = subprocess.run(["git", "-C", str(project.root)] + list(args),
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout


def git_text(project, ref, rel_path):
    """File content at a git ref ("" means the index), path relative to the project root."""
    code, out = git(project, "show", "%s:./%s" % (ref, rel_path))
    return out if code == 0 else None


def append_only_errors(project, base_items, current_items):
    errors = []
    mutable = set(project.mutable_fields)
    current_ids = [i.get("id") for i in current_items]
    for index, old in enumerate(base_items):
        old_id = old.get("id")
        if old_id not in current_ids:
            errors.append("%s was removed" % old_id)
            continue
        if index >= len(current_items) or current_items[index].get("id") != old_id:
            errors.append("%s moved from position %d" % (old_id, index))
        new = current_items[current_ids.index(old_id)]
        for key in sorted(set(old) | set(new)):
            if key in mutable:
                continue
            if old.get(key) != new.get(key):
                errors.append("%s: immutable field '%s' changed" % (old_id, key))
    return errors


def criteria_history_errors(project, base, staged):
    """Project criteria may not disappear, keep their origin, and bump the version on edits."""
    errors = []
    tree = "HEAD" if staged else base
    for directory in [project.criteria_dir]:
        rel_dir = project.rel(directory)
        code, out = git(project, "ls-tree", "-r", "--name-only", tree, "--", rel_dir)
        if code != 0:
            continue
        for name in out.splitlines():
            filename = Path(name).name
            if not name.endswith(".md") or filename.lower() == "readme.md" or filename.startswith("_"):
                continue
            old_text = git_text(project, tree, name)
            if old_text is None:
                continue
            if staged:
                new_text = git_text(project, "", name)
            else:
                path = project.root / name
                new_text = path.read_text(encoding="utf-8") if path.exists() else None
            if new_text is None:
                errors.append("criterion file %s was deleted (set status: retired instead)" % name)
                continue
            if new_text == old_text:
                continue
            try:
                old, new = parse_criterion(name, old_text), parse_criterion(name, new_text)
            except TodoError as exc:
                errors.append(str(exc))
                continue
            if old["origin"] != new["origin"]:
                errors.append("%s: origin changed from %s to %s" % (name, old["origin"], new["origin"]))
            if new["explicit_version"] and new["version"] <= old["version"]:
                errors.append("%s: content changed but version stayed %s" % (name, new["version"]))
    return errors


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def print_json(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def _copy_tree(source, target, names=None, skip=()):
    """Copy files from source into target. Returns the relative paths written."""
    written = []
    for path in sorted(Path(source).rglob("*")):
        rel = path.relative_to(source)
        if not path.is_file() or any(part in SKIP_COPY for part in rel.parts) or path.suffix == ".pyc":
            continue
        if names is not None and rel.parts[0] not in names:
            continue
        if any(rel.parts[0] == s for s in skip):
            continue
        dest = Path(target) / rel
        if dest.exists() and dest.read_bytes() == path.read_bytes():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(str(path), str(dest))
        if path.name == "todo.py":
            dest.chmod(0o755)
        written.append(rel.as_posix())
    return written


def import_criteria(project, source):
    """Copy a folder of criteria into the project. A file whose id matches an existing one replaces it."""
    source = project.resolve(source)
    if not source.is_dir():
        raise TodoError("criteria folder not found: %s" % source)
    existing = {c["id"]: Path(c["path"]) for c in project.all_criteria().values()}
    copied, replaced = [], []
    for path in criterion_files(source):
        rel = path.relative_to(source)
        folder = rel.parent.as_posix()
        criterion = parse_criterion(path, folder_area=None if folder == "." else folder)
        dest = project.criteria_dir / rel
        old = existing.get(criterion["id"])
        if old is not None and old.resolve() != dest.resolve():
            old.unlink()
            replaced.append(project.rel(old))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(str(path), str(dest))
        copied.append(project.rel(dest))
    project._criteria = None
    return copied, replaced


CLAUDE_MD_BLOCK = """<!-- todo-loop:start -->
## todo-loop

This project is built with a judged todo-list loop. Everything it uses is in
`.todo-loop/`. Before you work on the project, read `.todo-loop/LOOP.md`.
The next step is always: `python3 .todo-loop/todo.py next`.
<!-- todo-loop:end -->
"""


def cmd_init(project, args):
    if (project.state_dir / "config.json").exists():
        raise TodoError("%s is already initialized; to take a newer engine and prompts, "
                        "run `upgrade --from <scaffold folder>`" % project.root)
    if ENGINE_DIR == project.state_dir.resolve():
        raise TodoError("run init with the scaffold's todo.py, not a project's copy")
    project.root.mkdir(parents=True, exist_ok=True)
    skip = ("criteria",) if args.no_defaults else ()
    written = _copy_tree(ENGINE_DIR, project.state_dir, skip=skip)
    if args.no_defaults:
        written += _copy_tree(ENGINE_DIR / "criteria", project.criteria_dir, names=("README.md",))
    config = read_json(project.state_dir / "config.json")
    if args.spec:
        config["spec"] = args.spec
    write_json(project.state_dir / "config.json", config)
    project.config = deep_merge(DEFAULT_CONFIG, config)
    created = [".todo-loop/ (%d files)" % len(written)]
    for directory in [project.criteria_dir, project.judgements_dir / "inbox"]:
        directory.mkdir(parents=True, exist_ok=True)
    for source in args.criteria or []:
        copied, replaced = import_criteria(project, source)
        created.append("%d criteria from %s" % (len(copied), source))
        created += ["  replaced %s" % r for r in replaced]
    project.save_state(project.load_state())
    if not project.todo_path.exists():
        write_json(project.todo_path, [])
        created.append(project.rel(project.todo_path))
    progress = project.resolve(project.config["progress_file"])
    if not progress.exists():
        text = (project.state_dir / "templates" / "progress.md").read_text(encoding="utf-8")
        progress.write_text(text.replace("{spec}", project.config["spec"])
                            .replace("{todo_file}", project.config["todo_file"]), encoding="utf-8")
        created.append(project.rel(progress))
    spec = project.resolve(project.config["spec"])
    if not spec.exists():
        spec.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(str(project.state_dir / "templates" / "spec.md"), str(spec))
        created.append("%s (from the spec template: fill it in before planning)" % project.rel(spec))
    if not args.no_claude_md:
        claude_md = project.root / "CLAUDE.md"
        text = claude_md.read_text(encoding="utf-8") if claude_md.exists() else ""
        if "<!-- todo-loop:start -->" not in text:
            claude_md.write_text((text.rstrip("\n") + "\n\n" if text.strip() else "") + CLAUDE_MD_BLOCK,
                                 encoding="utf-8")
            created.append("CLAUDE.md (todo-loop section)")
    for line in created:
        print("created %s" % line)
    project._criteria = None
    print("criteria: %d in %s" % (len(project.all_criteria()), project.rel(project.criteria_dir)))
    for error in project.criteria_errors:
        print("warning: %s" % error)
    project.criteria_errors = []
    print("engine: %s" % project.engine_command)
    print("next: %s" % project.next_action()["action"])


def cmd_upgrade(project, args):
    if not (project.state_dir / "config.json").exists():
        raise TodoError("%s is not initialized; run init first" % project.root)
    source = Path(os.path.expanduser(args.source)).resolve()
    if not (source / "todo.py").exists():
        raise TodoError("%s is not a todo-loop scaffold folder (no todo.py)" % source)
    if source == project.state_dir.resolve():
        raise TodoError("--from must be another scaffold, not this project's .todo-loop")
    if args.dry_run:
        written = [rel.relative_to(source).as_posix() for rel in sorted(source.rglob("*"))
                   if rel.is_file() and rel.relative_to(source).parts[0] in UPGRADABLE
                   and not any(p in SKIP_COPY for p in rel.parts) and rel.suffix != ".pyc"
                   and (not (project.state_dir / rel.relative_to(source)).exists()
                        or (project.state_dir / rel.relative_to(source)).read_bytes() != rel.read_bytes())]
    else:
        written = _copy_tree(source, project.state_dir, names=UPGRADABLE)
    for rel in written:
        print("%s .todo-loop/%s" % ("would update" if args.dry_run else "updated", rel))
    print("%d file(s)%s; criteria, config and project data were not touched. Review with `git diff`."
          % (len(written), " would change" if args.dry_run else " changed"))


def cmd_validate(project, args):
    errors = project.validate_items(project.load_items())
    criteria = project.all_criteria()
    errors += project.criteria_errors
    for key in ("criteria_dirs", "inherit_defaults", "defaults_dir", "disable"):
        if key in read_json(project.state_dir / "config.json", {}):
            errors.append("config.%s is no longer used: criteria live only in %s"
                          % (key, project.rel(project.criteria_dir)))
    if errors:
        print("\n".join(errors))
        raise TodoError("%d problem(s)" % len(errors))
    print("ok: %d items, %d criteria" % (len(project.load_items()), len(criteria)))


def cmd_status(project, args):
    data = project.status()
    if args.json:
        print_json(data)
        return
    it = data["items"]
    print("todo-loop: %s" % data["root"])
    print("items   %d active (%d superseded) · %d passing · %d open" %
          (it["active"], it["superseded"], it["passing"], it["failing"]))
    print("        awaiting judge %d · stale %d · blocked %d · waiting on deps %d" %
          (it["awaiting_judge"], it["stale"], it["blocked"], it["waiting_on_deps"]))
    if data["areas"]:
        print("areas   " + " · ".join("%s %s" % kv for kv in data["areas"].items()))
    cr = data["criteria"]
    origins = ", ".join("%s %d" % kv for kv in sorted(cr["by_origin"].items()))
    print("criteria %d active (%s) · fingerprint %s" % (cr["active"], origins, cr["fingerprint"]))
    plan = data["plan"]
    print("plan    %s" % ("not judged" if not plan else "%s (judged %d×, %s)" % (
        plan["verdict"], plan.get("runs", 0), "confirmed" if plan.get("confirmed") else "not confirmed")))
    if data["rounds"]:
        last = data["rounds"][-1]
        print("rounds  %d · last: %s, +%d items" % (len(data["rounds"]), last["verdict"], last["new_items"]))
    nxt = data["next"]
    detail = nxt.get("target") or ", ".join(nxt.get("targets", []))
    print("next    %s — %s" % (" ".join(x for x in (nxt["action"], detail) if x), nxt["reason"]))


def cmd_next(project, args):
    print_json(project.next_action())


def cmd_show(project, args):
    items = project.load_items()
    item = project.find(items, args.id)
    print_json(item)


def cmd_list(project, args):
    items = project.load_items()
    groups = project.classify(items)
    selected = items if args.filter == "all" else groups[args.filter]
    marks = {}
    for key, mark in (("passing", "x"), ("awaiting", "?"), ("stale", "~"), ("blocked", "b"), ("superseded", "-")):
        for entry in groups[key]:
            marks[entry["id"]] = mark
    if args.filter == "all":
        print("[x] judged pass  [?] awaiting judge  [~] stale  [b] blocked  [-] superseded  [ ] open")
    for item in selected:
        mark = marks.get(item["id"], " ")
        print("[%s] %s p%s %-12s %s" % (mark, item["id"], item.get("priority"), item.get("area") or "-",
                                        item["description"]))


def cmd_add(project, args):
    if args.file == "-":
        raw = sys.stdin.read()
    elif args.file:
        raw = Path(args.file).read_text(encoding="utf-8")
    else:
        raw = args.json
    if not raw:
        raise TodoError("give items with --json, --file PATH or --file - (stdin)")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise TodoError("input is not valid JSON: %s" % exc)
    data = data if isinstance(data, list) else [data]
    items = project.load_items()
    limit = project.config["loop"]["max_total_items"]
    if len(items) + len(data) > limit:
        raise TodoError("max_total_items (%d) would be exceeded; ask the user" % limit, code=3)
    added = []
    for entry in data:
        new = project.new_item(entry, items + added)
        added.append(new)
    project.save_items(items + added)
    for new in added:
        print("added %s: %s" % (new["id"], new["description"]))


def _bool(text):
    if text.lower() in ("true", "yes", "1"):
        return True
    if text.lower() in ("false", "no", "0"):
        return False
    raise argparse.ArgumentTypeError("expected true or false")


def cmd_mark(project, args):
    items = project.load_items()
    item = project.find(items, args.id)
    if successors(item):
        raise TodoError("%s is superseded by %s" % (args.id, ", ".join(successors(item))))
    if args.passes is True:
        if not (args.evidence or item.get("verified_by")):
            raise TodoError("give --evidence: a command, test or screenshot that shows it works")
        item["passes"] = True
        item["judged"] = None
        item["blocked"] = None
    elif args.passes is False:
        item["passes"] = False
    for evidence in args.evidence or []:
        if evidence not in item.setdefault("verified_by", []):
            item["verified_by"].append(evidence)
    if args.block:
        item["blocked"] = args.block
        item["passes"] = False
    if args.unblock:
        item["blocked"] = None
    if args.depends_on is not None:
        deps = list(dict.fromkeys(d.strip() for d in args.depends_on.split(",") if d.strip()))
        for dep in deps:
            project.find(items, dep)
        item["depends_on"] = deps
    if args.priority is not None:
        item["priority"] = args.priority
    project.save_items(items)
    print("%s: passes=%s, evidence=%d, blocked=%s, priority=%s" % (
        item["id"], str(item["passes"]).lower(), len(item.get("verified_by") or []),
        item.get("blocked") or "-", item.get("priority")))


def cmd_supersede(project, args):
    items = project.load_items()
    old = project.find(items, args.old)
    new_ids = list(dict.fromkeys(args.new))
    for new_id in new_ids:
        project.find(items, new_id)
    if old["id"] in new_ids:
        raise TodoError("an item cannot supersede itself")
    if successors(old):
        raise TodoError("%s is already superseded by %s" % (old["id"], ", ".join(successors(old))))
    old["superseded_by"] = new_ids[0] if len(new_ids) == 1 else new_ids
    if project._cycle_errors([{"id": i["id"], "depends_on": successors(i)} for i in items]):
        raise TodoError("supersede chain would form a cycle")
    project.save_items(items)
    print("%s is superseded by %s" % (old["id"], ", ".join(new_ids)))


def cmd_criteria(project, args):
    if args.target:
        criteria = project.criteria_for(args.target)
    else:
        criteria = sorted(project.all_criteria().values(), key=lambda c: c["id"])
    if args.json:
        print_json([{k: v for k, v in c.items() if k != "body" or args.full} for c in criteria])
        return
    for c in criteria:
        flag = "" if c["status"] == "active" else " [%s]" % c["status"]
        print("%s@%s (%s)%s — %s" % (c["id"], c["version"], c["origin"], flag, c["title"]))
        print("    %s" % project.rel(c["path"]))
        scope = {k: v for k, v in c["scope"].items() if v}
        if scope:
            print("    scope %s" % json.dumps(scope))
        if args.full:
            for q in c["gates"] + c["questions"]:
                print("    [%s] (%s) %s" % (q["id"], q["severity"], q["text"]))


def cmd_prompt(project, args):
    print(judge_prompt(project, args.target))


def cmd_record(project, args):
    if not args.file and not args.target:
        raise TodoError("give a target or --file")
    path = Path(args.file) if args.file else project.judgements_dir / "inbox" / ("%s.json" % args.target)
    results = []
    for verdict in load_verdicts(path):
        target = verdict.get("target") or args.target
        if args.target and target != args.target:
            raise TodoError("verdict file holds %s, expected %s" % (target, args.target))
        results.append(record_judgement(project, target, verdict, dry_run=args.dry_run))
    if not args.dry_run and not args.keep and path.parent.name == "inbox":
        path.unlink()
    print_json(results if len(results) > 1 else results[0])


def recurring_gaps(project, minimum=2):
    path = project.judgements_dir / "index.jsonl"
    if not path.exists():
        return []
    seen = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        for key in entry.get("no", []):
            bucket = seen.setdefault(key, {"question": key, "targets": [], "areas": []})
            if entry["target"] not in bucket["targets"]:
                bucket["targets"].append(entry["target"])
            if entry.get("area") and entry["area"] not in bucket["areas"]:
                bucket["areas"].append(entry["area"])
        for key, ids in (entry.get("refs") or {}).items():
            if key in seen:
                seen[key].setdefault("refs", set()).update(ids)
    items = project.load_items()
    gaps = []
    for gap in seen.values():
        if len(gap["targets"]) < minimum:
            continue
        covering = {i["id"] for i in items if i.get("origin") == "lens:%s" % gap["question"]}
        covering |= gap.pop("refs", set()) - set(gap["targets"])
        gap["covered_by"] = [{"id": i["id"], "done": project.done(items, i["id"])}
                             for i in items if i["id"] in covering]
        gaps.append(gap)
    return sorted(gaps, key=lambda g: (-len(g["targets"]), g["question"]))


def cmd_gaps(project, args):
    gaps = recurring_gaps(project, args.min)
    if args.uncovered:
        gaps = [g for g in gaps if not any(not c["done"] for c in g["covered_by"])]
    if args.json:
        print_json(gaps)
        return
    if not gaps:
        print("no question was answered 'no' for %d or more targets%s" % (
            args.min, " without an open item working on it" if args.uncovered else ""))
        return
    for gap in gaps:
        cover = ", ".join("%s %s" % (c["id"], "done" if c["done"] else "open") for c in gap["covered_by"])
        print("%-28s %d targets: %s%s%s" % (
            gap["question"], len(gap["targets"]), ", ".join(gap["targets"]),
            "  areas: %s" % ", ".join(gap["areas"]) if gap["areas"] else "",
            "  covered by: %s" % cover if cover else "  NOT COVERED"))


def cmd_criterion_planned(project, args):
    state = project.load_state()
    active = {c["id"]: c for c in project.active_criteria()}
    ids = [c["id"] for c in project.unplanned_criteria(state)] if args.all else args.ids
    if not ids:
        raise TodoError("give criterion ids or --all")
    for cid in ids:
        if cid not in active:
            raise TodoError("no active criterion %s" % cid)
        state["planned_criteria"][cid] = active[cid]["revision"]
    project.save_state(state)
    print("planned: %s" % ", ".join(ids))


def area_matrix(project):
    """For each area in the todo file: item count and the criteria that apply to its items."""
    items = project.active(project.load_items())
    criteria = [c for c in project.active_criteria() if "work" in (c["scope"]["phases"] or ["work"])]
    general = {c["id"] for c in criteria if not any(c["scope"][k] for k in ("categories", "areas", "tags"))}
    rows = {}
    for item in items:
        row = rows.setdefault(item.get("area") or "", {"items": 0, "criteria": set()})
        row["items"] += 1
        row["criteria"].update(c["id"] for c in criteria if criterion_applies(c, "work", item))
    result = []
    for area, row in sorted(rows.items()):
        specific = sorted(row["criteria"] - general)
        result.append({"area": area, "items": row["items"], "specific": specific,
                       "general": sorted(row["criteria"] & general)})
    return {"general": sorted(general), "areas": result}


def cmd_areas(project, args):
    data = area_matrix(project)
    if args.json:
        print_json(data)
        return
    print("every item: %s" % ", ".join(data["general"]))
    for row in data["areas"]:
        print("%-24s %3d items  %s" % (row["area"] or "(no area)", row["items"],
                                       ", ".join(row["specific"]) or "-- only general criteria"))


def cmd_confirm_plan(project, args):
    state = project.load_state()
    if not state.get("plan") or state["plan"].get("verdict") == "fail":
        raise TodoError("the plan must pass its judgement before the user confirms it")
    state["plan"]["confirmed"] = True
    project.save_state(state)
    print("plan confirmed")


def cmd_check(project, args):
    rel = project.rel(project.todo_path)
    if args.staged:
        base_text, current_text = git_text(project, "HEAD", rel), git_text(project, "", rel)
    else:
        base_text = git_text(project, args.base, rel)
        current_text = project.todo_path.read_text(encoding="utf-8") if project.todo_path.exists() else None
    errors = []
    if base_text and current_text:
        try:
            errors += append_only_errors(project, json.loads(base_text), json.loads(current_text))
        except json.JSONDecodeError as exc:
            errors.append("todo file is not valid JSON: %s" % exc)
    elif base_text and not current_text:
        errors.append("%s was deleted" % rel)
    errors += criteria_history_errors(project, args.base, args.staged)
    if errors:
        print("\n".join(errors))
        raise TodoError("append-only check failed (%d problem(s))" % len(errors))
    print("ok: append-only rules hold")


def cmd_install_hook(project, args):
    code, out = git(project, "rev-parse", "--git-path", "hooks")
    if code != 0:
        raise TodoError("not a git repository: %s" % project.root)
    hook = project.root / out.strip() / "pre-commit"
    code, top = git(project, "rev-parse", "--show-toplevel")
    root = os.path.relpath(str(project.root), top.strip()) if code == 0 else str(project.root)
    marker = "# todo-loop append-only check"
    line = ('root="%s"; engine="$root/.todo-loop/todo.py"; if [ -f "$engine" ]; then '
            'python3 "$engine" --root "$root" check-append-only --staged || exit 1; '
            'else echo "todo-loop: $engine not found; append-only check skipped" >&2; fi' % root)
    if hook.exists():
        text = hook.read_text(encoding="utf-8")
        if marker in text:
            print("hook already installed: %s" % hook)
            return
        text = text.rstrip("\n") + "\n\n%s\n%s\n" % (marker, line)
    else:
        text = "#!/bin/sh\n%s\n%s\n" % (marker, line)
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(text, encoding="utf-8")
    hook.chmod(0o755)
    print("installed %s" % hook)


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _set_frontmatter(text, key, value):
    pattern = re.compile(r"^%s:.*$" % re.escape(key), re.M)
    end = text.index("\n---", 3)
    head, tail = text[:end], text[end:]
    if pattern.search(head):
        head = pattern.sub("%s: %s" % (key, value), head, count=1)
    else:
        head += "\n%s: %s" % (key, value)
    return head + tail


def cmd_criterion_new(project, args):
    cid = _slug(args.id)
    if cid in project.all_criteria():
        raise TodoError("criterion %s already exists: %s" % (cid, project.all_criteria()[cid]["path"]))
    directory = project.criteria_dir / args.dir if args.dir else project.criteria_dir
    path = directory / ("%s.md" % cid)
    if path.exists():
        raise TodoError("%s exists" % path)
    scope_lines = ["scope:"]
    for key in SCOPE_KEYS:
        values = [v.strip() for v in (getattr(args, key) or "").split(",") if v.strip()]
        if key == "phases" and not values:
            values = ["work"]
        scope_lines.append("  %s: [%s]" % (key, ", ".join(values)))
    gates = "\n".join("- [G%d] %s" % (n, t) for n, t in enumerate(args.gate or [], 1)) or "<!-- none -->"
    asked = [("should", q) for q in args.question or []] + [("could", q) for q in args.could or []]
    questions = "\n".join("- [Q%d] (%s) %s" % (n, sev, t) for n, (sev, t) in enumerate(asked, 1)) \
        or "<!-- none -->"
    if not args.gate and not asked:
        raise TodoError("give at least one --gate, --question or --could")
    evidence = "\n".join("- %s" % e for e in args.evidence or []) or "- <!-- how the judge checks this -->"
    text = "\n".join([
        "---", "id: %s" % cid, "title: %s" % args.title, *scope_lines,
        "origin: %s" % args.origin, "status: active", "version: 1",
        'source: "%s"' % (args.source or "").replace('"', "'"), "---", "",
        args.why or "Why this matters to the user.", "", "## Gates", "", gates, "",
        "## Questions", "", questions, "", "## Evidence", "", evidence, "", "## Changelog", "",
        "- v1 (%s): created by %s. %s" % (now_iso()[:10], args.origin, args.source or ""), ""])
    directory.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    parse_criterion(path)
    _log_criteria(project, cid, 1, args.origin, "created")
    print("created %s" % project.rel(path))


def cmd_criteria_import(project, args):
    copied, replaced = import_criteria(project, args.dir)
    for path in replaced:
        print("replaced %s" % path)
    for path in copied:
        criterion = parse_criterion(project.root / path)
        _log_criteria(project, criterion["id"], criterion["version"], criterion["origin"],
                      "imported from %s" % args.dir)
        print("copied %s" % path)


def cmd_criterion_bump(project, args):
    criteria = project.all_criteria()
    if args.id not in criteria:
        raise TodoError("no criterion %s" % args.id)
    criterion = criteria[args.id]
    path = Path(criterion["path"])
    version = criterion["version"] + 1
    text = _set_frontmatter(path.read_text(encoding="utf-8"), "version", str(version))
    if args.status:
        text = _set_frontmatter(text, "status", args.status)
    entry = "- v%d (%s): %s" % (version, now_iso()[:10], args.note)
    if "## Changelog" in text:
        text = text.rstrip("\n") + "\n" + entry + "\n"
    else:
        text = text.rstrip("\n") + "\n\n## Changelog\n\n" + entry + "\n"
    path.write_text(text, encoding="utf-8")
    parse_criterion(path)
    _log_criteria(project, args.id, version, criterion["origin"], args.note)
    project._criteria = None
    stale = project.classify(project.load_items())["stale"]
    print("%s is now v%d; %d item(s) need a new judgement" % (args.id, version, len(stale)))


def _log_criteria(project, cid, version, origin, note):
    state = project.load_state()
    state["criteria_log"].append({"at": now_iso(), "criterion": cid, "version": version,
                                  "origin": origin, "note": note})
    project.save_state(state)


def build_parser():
    parser = argparse.ArgumentParser(prog="todo.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=None,
                        help="project root (default: the project this copy of todo.py belongs to, "
                             "else the current folder)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="copy the scaffold into <root>/.todo-loop and create the project files")
    p.add_argument("--spec", help="path of the spec or PRD (default spec.md; created from a template if missing)")
    p.add_argument("--criteria", action="append", metavar="DIR",
                   help="copy the criteria in DIR into the project (repeatable); same id replaces a default")
    p.add_argument("--no-defaults", action="store_true", help="do not copy the default criteria")
    p.add_argument("--no-claude-md", action="store_true", help="do not add a todo-loop section to CLAUDE.md")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("upgrade", help="replace the engine, prompts, docs and templates from a newer scaffold")
    p.add_argument("--from", dest="source", required=True, metavar="DIR", help="the scaffold folder")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_upgrade)

    p = sub.add_parser("criteria-import", help="copy a folder of criteria into the project")
    p.add_argument("dir")
    p.set_defaults(func=cmd_criteria_import)

    sub.add_parser("validate", help="check todo.json and criteria").set_defaults(func=cmd_validate)

    p = sub.add_parser("status", help="summary of items, criteria, rounds and the next action")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    sub.add_parser("next", help="the next action as JSON").set_defaults(func=cmd_next)

    p = sub.add_parser("show", help="print one item")
    p.add_argument("id")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("list", help="list items")
    p.add_argument("filter", nargs="?", default="all",
                   choices=["all", "ready", "failing", "passing", "awaiting", "stale", "blocked", "waiting", "superseded"])
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("add", help="append items (id and passes are set for you)")
    p.add_argument("--json", help="one item object or an array")
    p.add_argument("--file", help="file with items, or - for stdin")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("mark", help="change the mutable fields of an item")
    p.add_argument("id")
    p.add_argument("--passes", type=_bool)
    p.add_argument("--evidence", action="append", help="add to verified_by (repeatable)")
    p.add_argument("--block", metavar="REASON")
    p.add_argument("--unblock", action="store_true")
    p.add_argument("--priority", type=int)
    p.add_argument("--depends-on", metavar="IDS", help="replace depends_on with a comma-separated id list ('' clears it)")
    p.set_defaults(func=cmd_mark)

    p = sub.add_parser("supersede", help="replace OLD with one or more NEW items (all must exist)")
    p.add_argument("old")
    p.add_argument("new", nargs="+")
    p.set_defaults(func=cmd_supersede)

    p = sub.add_parser("criteria", help="list criteria, or the ones that apply to a target")
    p.add_argument("target", nargs="?", help="item id, PLAN or ROUND")
    p.add_argument("--full", action="store_true", help="show gates and questions")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_criteria)

    p = sub.add_parser("prompt", help="print the brief for a judge subagent")
    p.add_argument("target", help="item id, PLAN or ROUND")
    p.set_defaults(func=cmd_prompt)

    p = sub.add_parser("record-judgement", help="apply a judge verdict")
    p.add_argument("target", nargs="?", help="item id, PLAN or ROUND")
    p.add_argument("--file", help="verdict JSON (default: .todo-loop/judgements/inbox/<target>.json)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--keep", action="store_true", help="keep the inbox file")
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("gaps", help="questions answered 'no' across several targets (evolve trigger)")
    p.add_argument("--min", type=int, default=2, help="minimum number of targets (default 2)")
    p.add_argument("--uncovered", action="store_true",
                   help="hide gaps that an open item already works on")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_gaps)

    p = sub.add_parser("criterion-planned", help="record that the plan covers new or changed criteria")
    p.add_argument("ids", nargs="*")
    p.add_argument("--all", action="store_true", help="every criterion that next lists")
    p.set_defaults(func=cmd_criterion_planned)

    p = sub.add_parser("areas", help="which criteria apply to each part (area) of the program")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_areas)

    sub.add_parser("confirm-plan", help="record that the user approved the plan").set_defaults(func=cmd_confirm_plan)

    p = sub.add_parser("check-append-only", help="compare with git: no removed items, no edited immutable fields")
    p.add_argument("--base", default="HEAD")
    p.add_argument("--staged", action="store_true", help="compare the index with HEAD (pre-commit)")
    p.set_defaults(func=cmd_check)

    sub.add_parser("install-hook", help="add check-append-only to .git/hooks/pre-commit").set_defaults(
        func=cmd_install_hook)

    p = sub.add_parser("criterion-new", help="create a project criterion file")
    p.add_argument("--id", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--origin", choices=["user", "agent"], required=True)
    p.add_argument("--why", help="one or two sentences: why it matters")
    p.add_argument("--gate", action="append", help="a must-pass condition (repeatable)")
    p.add_argument("--question", action="append", help="a should-question: 'no' adds an item (repeatable)")
    p.add_argument("--could", action="append", help="a could-question: 'no' is only recorded (repeatable)")
    p.add_argument("--evidence", action="append", help="how the judge checks it (repeatable)")
    p.add_argument("--categories", help="comma-separated")
    p.add_argument("--areas", help="comma-separated")
    p.add_argument("--tags", help="comma-separated")
    p.add_argument("--phases", help="comma-separated: plan, work, round (default: work)")
    p.add_argument("--source", help="where this came from (user message, judgement file)")
    p.add_argument("--dir", help="subfolder of the criteria folder, e.g. cli or api/auth "
                                 "(a file there without a scope applies to that area)")
    p.set_defaults(func=cmd_criterion_new)

    p = sub.add_parser("criterion-bump", help="increase a criterion version after an edit")
    p.add_argument("id")
    p.add_argument("--note", required=True, help="what changed and why")
    p.add_argument("--status", choices=["active", "proposed", "retired"])
    p.set_defaults(func=cmd_criterion_bump)
    for command in sub.choices.values():
        # --root works before or after the command name.
        command.add_argument("--root", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.root is None:
        own = ENGINE_DIR.name == STATE_DIRNAME and (ENGINE_DIR / "config.json").exists()
        args.root = str(ENGINE_DIR.parent) if own else "."
    project = None
    try:
        project = Project(args.root)
        args.func(project, args)
    except TodoError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return exc.code
    finally:
        if project is not None and args.command != "validate":
            for error in project.criteria_errors:
                print("warning: %s (run validate)" % error, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
