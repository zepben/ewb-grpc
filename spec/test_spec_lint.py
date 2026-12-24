#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
Lint rules for the yaml model specification files in this directory.

Formatting is checked by yamllint (`.yamllint.yaml`) and structure by the JSON schemas in `schemas/`. This module
validates against those schemas, and checks the rules that need more than one file, or the ewb style from LESSONS.md.

Run with `python -m pytest spec`.

Every rule runs on every file. Violations that already existed when a rule was introduced are listed in
`known_violations.yaml`, keyed by test and tree, and are reported as a warning rather than a failure. A rule fails on
any violation that isn't listed, and on any listed violation that no longer occurs, so remove entries as you fix them.
"""

import json
import re
import warnings
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any, cast

import pytest
import yaml
from jsonschema import Draft202012Validator, ValidationError

SPEC_DIR = Path(__file__).parent
SCHEMA_DIR = SPEC_DIR / "schemas"
KNOWN_VIOLATIONS_FILE = SPEC_DIR / "known_violations.yaml"
TREES = ["ewb", "TC57CIM"]

METADATA_FILE = "__metadata.yaml"
DIAGRAMS_FILE = "__diagrams.yml"

BUILTIN_TYPES = {"String", "Boolean", "Integer", "Long", "Float", "Double"}
LIST_TYPE_SUFFIX = " list"
ENUM = "enum"

CAMEL_CASE = re.compile(r"^[a-z][A-Za-z0-9]*$")
# Matches the marker and the escaped forms of it found in older spec files, as profile-manager's Zbex.kt does.
OLD_ZBEX_MARKER = re.compile(r"[\\/]?\[ZBEX[\\/]?]")


class KnownViolationsWarning(UserWarning):
    pass


@dataclass(frozen=True)
class SpecFile:
    path: Path
    data: Any

    @property
    def rel(self) -> str:
        return self.path.relative_to(SPEC_DIR).as_posix()

    @property
    def is_metadata(self) -> bool:
        return self.path.name == METADATA_FILE

    @property
    def is_diagrams(self) -> bool:
        return self.path.name == DIAGRAMS_FILE

    @property
    def is_class(self) -> bool:
        return not self.path.name.startswith("__")

    @property
    def is_enum(self) -> bool:
        return self.data.get("type") == ENUM

    @property
    def schema(self) -> str:
        return (
            "metadata"
            if self.is_metadata
            else "diagrams" if self.is_diagrams else "class"
        )

    def attributes(self) -> list[dict]:
        return self.data.get("attributes") or []

    def associations(self) -> list[dict]:
        return self.data.get("associations") or []


def spec_paths(tree: str) -> list[Path]:
    return [
        p
        for p in sorted((SPEC_DIR / tree).rglob("*"))
        if p.is_file() and p.suffix in (".yaml", ".yml")
    ]


@cache
def spec_files(tree: str) -> tuple[SpecFile, ...]:
    return tuple(
        SpecFile(p, yaml.safe_load(p.read_text(encoding="utf-8")))
        for p in spec_paths(tree)
    )


def class_files(tree: str) -> list[SpecFile]:
    return [f for f in spec_files(tree) if f.is_class]


@cache
def class_names(tree: str) -> frozenset[str]:
    return frozenset(f.data["name"] for f in class_files(tree))


@cache
def validator(schema: str) -> Draft202012Validator:
    return Draft202012Validator(
        json.loads((SCHEMA_DIR / f"{schema}.schema.json").read_text(encoding="utf-8"))
    )


per_tree = pytest.mark.parametrize("tree", TREES)
ewb_only = pytest.mark.parametrize("tree", ["ewb"])


def per_file():
    """Parametrise a test over all files in `TREES`"""
    return pytest.mark.parametrize(
        "tree,path",
        [
            pytest.param(tree, path, id=path.relative_to(SPEC_DIR).as_posix())
            for tree in TREES
            for path in spec_paths(tree)
        ],
    )


@cache
def known_violations() -> dict[str, dict[str, list[str]]]:
    known = yaml.safe_load(KNOWN_VIOLATIONS_FILE.read_text(encoding="utf-8")) or {}
    for test, trees in known.items():
        if unknown := set(trees) - set(TREES):
            raise ValueError(
                f"{KNOWN_VIOLATIONS_FILE.name}: {test} must be keyed by tree {TREES}, found {sorted(unknown)}"
            )
    return known


@pytest.fixture
def check(request, tree) -> Callable[..., None]:
    """
    Returns a function that fails the test for any violation not listed in `known_violations.yaml` for this test and
    tree, or any listed violation that no longer occurs. Pass `prefix` to only consider listed violations starting
    with it, for tests that check one file at a time.
    """
    test = request.node.originalname

    def check_violations(violations: list[str], prefix: str = ""):
        known = Counter(
            v
            for v in known_violations().get(test, {}).get(tree, [])
            if v.startswith(prefix)
        )
        found = Counter(violations)
        new = sorted((found - known).elements())
        fixed = sorted((known - found).elements())
        remaining = sum((found & known).values())

        if remaining:
            warnings.warn(
                KnownViolationsWarning(
                    f"{test}[{tree}]: {remaining} known violation(s) remain, see {KNOWN_VIOLATIONS_FILE.name}"
                )
            )

        problems = [f"new violation: {v}" for v in new]
        problems += [
            f"fixed, remove from {KNOWN_VIOLATIONS_FILE.name}: {v}" for v in fixed
        ]
        assert not problems, f"{len(problems)} problem(s):\n  " + "\n  ".join(problems)

    return check_violations


def schema_error(error: ValidationError) -> str:
    where = "/".join(map(str, error.absolute_path)) or "<root>"
    if error.validator == "uniqueItems":
        items = [json.dumps(i, sort_keys=True) for i in cast(list, error.instance)]
        duplicates = sorted({i for i in items if items.count(i) > 1})
        return f"{where}: has duplicate items {', '.join(duplicates)}"

    # Special case for services list.
    if (
        error.validator == "maxItems"
        and list(error.schema_path)[-2:] == ["then", "maxItems"]
        and error.absolute_path
        and error.absolute_path[-1] == "services"
    ):
        return f"{where}: 'Inline' cannot be combined with other items."

    return f"{where}: {error.message}"


def descriptions(f: SpecFile) -> list[tuple[str, str]]:
    found = [(f.rel, f.data.get("description"))]
    found += [
        (f"{f.rel} attribute {a.get('name')}", a.get("description"))
        for a in f.attributes()
    ]
    for a in f.associations():
        for key in ("sourceDescription", "targetDescription"):
            found.append(
                (
                    f"{f.rel} association {a.get('source')}->{a.get('target')} {key}",
                    a.get(key),
                )
            )
    return [(where, d) for where, d in found if d]


@pytest.mark.parametrize("schema", ["class", "metadata", "diagrams"])
def test_schemas_are_valid(schema):
    Draft202012Validator.check_schema(validator(schema).schema)


@per_file()
def test_matches_schema(tree, path, check):
    """
    Validates the file against its schema in `schemas/`

    Checks the following:
    - Only known keys are used, and required keys are present.
    - Names, types, descriptions and references are strings, and `nullable` is a boolean.
    - A top level `type` is only ever `enum`. Attributes of an enum have type `enum`, and attributes of anything
      else do not.
    - Cardinalities are `n` or `n..m`, where `m` is a number or `*`.
    - `ancestors`, `descendants` and the classes of a diagram contain no duplicates.
    - Diagram `show` values are `both`, `inheritance` or `relationships`.
    """
    f = next(f for f in spec_files(tree) if f.path == path)
    check(
        [
            f"{f.rel}: {schema_error(e)}"
            for e in validator(f.schema).iter_errors(f.data)
        ],
        prefix=f"{f.rel}: ",
    )


@per_tree
def test_file_names(tree, check):
    """
    - File names contain no spaces.
    - Files use the `.yaml` extension.
    """
    violations = []
    for path in sorted((SPEC_DIR / tree).rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(SPEC_DIR).as_posix()
        if " " in path.name:
            violations.append(f"{rel}: file name contains a space")
        if path.suffix not in (".yaml", ".yml"):
            violations.append(f"{rel}: expected a .yaml extension")
    check(violations)


@per_tree
def test_class_name_matches_file_name(tree, check):
    check(
        [
            f"{f.rel}: name '{f.data.get('name')}' does not match the file name"
            for f in class_files(tree)
            if f.data.get("name") != f.path.stem
        ]
    )


@per_tree
def test_metadata_name_matches_directory(tree, check):
    check(
        [
            f"{f.rel}: name '{f.data.get('name')}' does not match the directory '{f.path.parent.name}'"
            for f in spec_files(tree)
            if f.is_metadata and f.data.get("name") != f.path.parent.name
        ]
    )


@per_tree
def test_every_directory_has_metadata(tree, check):
    check(
        [
            f"{d.relative_to(SPEC_DIR)}: missing {METADATA_FILE}"
            for d in sorted((SPEC_DIR / tree).rglob("*"))
            if d.is_dir()
            and d.name != "__pycache__"
            and not (d / METADATA_FILE).is_file()
        ]
    )


@per_tree
def test_attribute_names_are_unique(tree, check):
    violations = []
    for f in class_files(tree):
        seen = set()
        for a in f.attributes():
            if a.get("name") in seen:
                violations.append(f"{f.rel}: duplicate attribute '{a.get('name')}'")
            seen.add(a.get("name"))
    check(violations)


@per_tree
def test_associations_involve_their_class(tree, check):
    check(
        [
            f"{f.rel}: association {a.get('source')}->{a.get('target')} does not involve {f.data.get('name')}"
            for f in class_files(tree)
            for a in f.associations()
            if f.data.get("name") not in (a.get("source"), a.get("target"))
        ]
    )


@per_tree
def test_association_ends_are_complete(tree, check):
    """
    - `sourceName` and `sourceCardinality` are both present or both absent.
    - `targetName` and `targetCardinality` are both present or both absent.
    """
    violations = []
    for f in class_files(tree):
        for a in f.associations():
            for end in ("source", "target"):
                if (f"{end}Name" in a) != (f"{end}Cardinality" in a):
                    violations.append(
                        f"{f.rel} association {a.get('source')}->{a.get('target')}: "
                        f"{end}Name and {end}Cardinality must both be present or both be absent"
                    )
    check(violations)


@per_tree
def test_class_names_are_unique(tree, check):
    seen = {}
    violations = []
    for f in class_files(tree):
        name = f.data.get("name")
        if name in seen:
            violations.append(
                f"{f.rel}: class '{name}' is already defined in {seen[name]}"
            )
        else:
            seen[name] = f.rel
    check(violations)


@per_tree
def test_attribute_types_resolve(tree, check):
    known = class_names(tree) | BUILTIN_TYPES | {ENUM}
    check(
        [
            f"{f.rel} attribute {a.get('name')}: unknown type '{a.get('type')}'"
            for f in class_files(tree)
            for a in f.attributes()
            if str(a.get("type")).removesuffix(LIST_TYPE_SUFFIX) not in known
        ]
    )


@per_tree
def test_class_references_resolve(tree, check):
    """
    Each of these names a class defined in the same tree:

    - Every entry in `ancestors`.
    - Every entry in `descendants`.
    - The `source` and `target` of every association.
    """
    known = class_names(tree)
    violations = []
    for f in class_files(tree):
        for key in ("ancestors", "descendants"):
            violations += [
                f"{f.rel}: unknown {key[:-1]} '{c}'"
                for c in f.data.get(key) or []
                if c not in known
            ]
        for a in f.associations():
            for end in ("source", "target"):
                if a.get(end) not in known:
                    violations.append(
                        f"{f.rel}: unknown association {end} '{a.get(end)}'"
                    )
    check(violations)


@per_tree
def test_descendants_list_their_ancestor(tree, check):
    by_name = {f.data.get("name"): f for f in class_files(tree)}
    check(
        [
            f"{f.rel}: descendant '{d}' does not list '{f.data['name']}' as an ancestor"
            for f in class_files(tree)
            for d in f.data.get("descendants") or []
            if d in by_name
            and f.data["name"] not in (by_name[d].data.get("ancestors") or [])
        ]
    )


@per_tree
def test_diagrams_resolve(tree, check):
    """
    - No two diagrams share a `path`.
    - The directory containing each diagram `path` exists in the tree.
    - Every class in a diagram, whether a plain name or a `name`/`show` entry, is defined in the same tree.
    """
    known = class_names(tree)
    violations = []
    for f in spec_files(tree):
        if not f.is_diagrams:
            continue
        paths = set()
        for diagram in f.data.get("diagrams") or []:
            where = f"{f.rel} diagram {diagram.get('path')}"
            path = diagram.get("path", "")
            if path in paths:
                violations.append(f"{where}: duplicate diagram path")
            paths.add(path)
            if not (SPEC_DIR / tree / path).parent.is_dir():
                violations.append(f"{where}: directory for diagram path does not exist")
            for c in diagram.get("classes") or []:
                name = c.get("name") if isinstance(c, dict) else c
                if name not in known:
                    violations.append(f"{where}: unknown class '{name}'")
    check(violations)


# ---------------------------------------------------------------------------------------------------------------------
# ewb style, see LESSONS.md
# ---------------------------------------------------------------------------------------------------------------------


@ewb_only
def test_zbex_is_not_in_description(tree, check):
    """
    Applies to class, metadata, attribute and association descriptions in ewb:

    - The marker used to be at the start of the description. Check they have all been removed.
    """
    violations = []
    for f in spec_files("ewb"):
        for where, description in descriptions(f):
            markers = OLD_ZBEX_MARKER.findall(description)
            if markers:
                violations.append(f"{where}: [ZBEX] can no longer be included in the description")
    check(violations)


@ewb_only
def test_extensions_are_zbex(tree, check):
    check(
        [
            f"{f.rel}: classes under extensions must be marked as ZBEX"
            for f in class_files("ewb")
            if f.path.relative_to(SPEC_DIR / "ewb").parts[0] == "extensions"
            and not (f.data.get("isZbex"))
        ]
    )


@ewb_only
def test_zbex_classes_are_extensions(tree, check):
    check(
        [
            f"{f.rel}: classes marked as ZBEX must be under extensions"
            for f in class_files("ewb")
            if f.data.get("isZbex")
            and not (f.path.relative_to(SPEC_DIR / "ewb").parts[0] == "extensions")
        ]
    )


@ewb_only
def test_zbex_class_attributes_are_zbex(tree, check):
    check(
        [
            f"{f.rel} attribute {a.get('name')}: attributes of a ZBEX class must also be ZBEX"
            for f in class_files("ewb")
            if f.data.get("isZbex")
            for a in f.attributes()
            if not (a.get("isZbex") or False)
        ]
    )


@ewb_only
def test_classes_have_descriptions(tree, check):
    check(
        [
            f"{f.rel}: missing description"
            for f in class_files("ewb")
            if not f.data.get("description")
        ]
    )


@ewb_only
def test_attributes_have_descriptions(tree, check):
    check(
        [
            f"{f.rel} attribute {a.get('name')}: missing description"
            for f in class_files("ewb")
            for a in f.attributes()
            if not a.get("description")
        ]
    )


@ewb_only
def test_attribute_names_are_camel_case(tree, check):
    check(
        [
            f"{f.rel} attribute {a.get('name')}: attribute names must be camelCase"
            for f in class_files("ewb")
            if not f.is_enum
            for a in f.attributes()
            if not CAMEL_CASE.match(str(a.get("name")))
        ]
    )


@ewb_only
def test_leaf_classes_must_have_service(tree, check):
    check(
        [
            f"{f.rel}: leaf classes must have services"
            for f in class_files("ewb")
            if f.data.get("type") != "enum"
               and not f.data.get("descendants")
               and not f.data.get("services")
        ]
    )


@ewb_only
def test_only_leaf_classes_can_have_service(tree, check):
    check(
        [
            f"{f.rel}: only leaf classes can have services"
            for f in class_files("ewb")
            if f.data.get("type") != "enum"
               and f.data.get("descendants")
               and f.data.get("services")
        ]
    )


@ewb_only
def test_enum_classes_cant_have_service(tree, check):
    check(
        [
            f"{f.rel}: enum classes can't have services"
            for f in class_files("ewb")
            if f.data.get("type") == "enum"
               and f.data.get("services")
        ]
    )


@ewb_only
def test_all_classes_have_since(tree, check):
    check(
        [
            f"{f.rel}: all EWB profile classes must have a since value"
            for f in class_files("ewb")
            if not f.data.get("since")
        ]
    )
