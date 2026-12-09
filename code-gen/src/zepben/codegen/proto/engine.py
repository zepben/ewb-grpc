#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
Compares the spec with the proto definitions (`check`), and extends the proto definitions to match the spec (`sync`).

Sync only ever adds: new files for new classes, new fields at the end of existing messages, new values at the end of
existing enums, and new entries in the aggregate oneofs. New fields are numbered from the highest number already used
by the message (or recorded for it in proto.lock) plus one. Nothing is removed, renamed or renumbered.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum as PyEnum
from pathlib import Path
from typing import Optional

from zepben.codegen.generators import InvalidYamlError
from zepben.codegen.proto.emit import INDENT, render_enum, render_enum_value, render_field, render_file, \
    render_message
from zepben.codegen.proto.index import Definition, ProtoIndex, ProtoLock
from zepben.codegen.proto.mapping import Aggregate, Baseline, Mapping
from zepben.codegen.proto.model import ExpectedMember, Location, Locator, MemberKind, NULL_VALUE, STRUCT_IMPORT, \
    TypeRef, aggregate_field_name, expected_members
from zepben.codegen.proto.naming import derive_alias, relative_type_name, upper_snake
from zepben.codegen.proto.parser import Enum, Message
from zepben.codegen.spec import Spec, SpecClass

ANY_TYPE = "google.protobuf.Any"
CIM_PROTO_DIR = "zepben/protobuf/cim/"


class FindingKind(PyEnum):
    NEW_CLASS = "new class"
    MISSING_MEMBER = "missing member"
    TYPE_MISMATCH = "type mismatch"
    PROTO_ONLY = "proto only"
    PROTO_ONLY_CLASS = "proto only class"
    AGGREGATE_MISSING = "missing aggregate entry"
    AGGREGATE_EXTRA = "unexpected aggregate entry"
    STALE_BASELINE = "stale baseline entry"
    ERROR = "error"


SYNCABLE = {FindingKind.NEW_CLASS, FindingKind.MISSING_MEMBER, FindingKind.AGGREGATE_MISSING}


@dataclass
class Finding:
    kind: FindingKind
    subject: str
    """Spec class, or aggregate message name."""
    member: Optional[str]
    detail: str
    accepted: bool = False
    key: Optional[str] = None
    """The baseline value that accepts this finding, for type mismatches."""

    def __str__(self):
        where = f"{self.subject}.{self.member}" if self.member else self.subject
        return f"[{self.kind.value}] {where}: {self.detail}"


@dataclass
class ClassReport:
    spec_class: SpecClass
    location: Location
    expected: list[ExpectedMember]
    missing: list[ExpectedMember] = field(default_factory=list)
    """Members sync would add."""
    findings: list[Finding] = field(default_factory=list)
    skipped: bool = False
    """Listed as not generated."""


@dataclass
class AggregateReport:
    aggregate: Aggregate
    missing: list[Location] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)


@dataclass
class Report:
    classes: dict[str, ClassReport] = field(default_factory=dict)
    aggregates: list[AggregateReport] = field(default_factory=list)
    proto_only_classes: list[Finding] = field(default_factory=list)
    stale: list[Finding] = field(default_factory=list)

    @property
    def findings(self) -> list[Finding]:
        result = [f for c in self.classes.values() for f in c.findings]
        result += [f for a in self.aggregates for f in a.findings]
        return result + self.proto_only_classes + self.stale

    @property
    def failures(self) -> list[Finding]:
        return [f for f in self.findings if not f.accepted]


@dataclass
class Paths:
    repo: Path

    @property
    def spec(self) -> Path:
        return self.repo / "spec" / "ewb"

    @property
    def proto(self) -> Path:
        return self.repo / "proto"

    @property
    def lock(self) -> Path:
        return self.repo / "proto" / "zepben" / "proto.lock"

    @property
    def mapping(self) -> Path:
        return self.repo / "code-gen" / "proto-mapping.yaml"

    @property
    def baseline(self) -> Path:
        return self.repo / "code-gen" / "proto-baseline.yaml"


class ProtoProject:

    def __init__(self, paths: Paths, baseline: Optional[Baseline] = None):
        self.paths = paths
        self.spec = Spec(paths.spec)
        self.index = ProtoIndex(paths.proto)
        self.lock = ProtoLock(paths.lock)
        self.mapping = Mapping.load(paths.mapping) if paths.mapping.exists() else Mapping()
        self.baseline = baseline if baseline is not None else Baseline.load(paths.baseline)
        self.locator = Locator(self.spec, self.index, self.mapping)
        self.base_aliases = self.index.base_aliases()
        self.known_packages = set(self.index.packages)
        for spec_class in self.spec:
            parts = self.locator.locate(spec_class.name).package.split(".")
            self.known_packages.update(".".join(parts[:i]) for i in range(1, len(parts) + 1))

    # Comparison

    def report(self) -> Report:
        report = Report()
        for spec_class in self.spec:
            report.classes[spec_class.name] = self._class_report(spec_class)
        for aggregate in self.mapping.aggregates:
            report.aggregates.append(self._aggregate_report(aggregate, report))
        report.proto_only_classes = self._proto_only_classes()
        report.stale = self._stale_baseline(report)
        return report

    def _proto_only_classes(self) -> list[Finding]:
        """CIM definitions with no spec class, e.g. because the spec class was deleted."""
        spec_names = {self.mapping.proto_class_name(c.name) for c in self.spec}
        findings = []
        for path, proto_file in sorted(self.index.files.items()):
            if not path.startswith(CIM_PROTO_DIR):
                continue
            for definition in [*proto_file.messages, *proto_file.enums]:
                if definition.name not in spec_names:
                    accepted = definition.name in self.baseline.proto_only_classes
                    findings.append(Finding(FindingKind.PROTO_ONLY_CLASS, definition.name, None,
                                            f"is defined in {path} but isn't a spec class", accepted))
        return findings

    def _class_report(self, spec_class: SpecClass) -> ClassReport:
        location = self.locator.locate(spec_class.name)
        try:
            expected = expected_members(spec_class, self.spec, self.locator, self.mapping, self.base_aliases)
        except InvalidYamlError as e:
            result = ClassReport(spec_class, location, [])
            result.findings.append(Finding(FindingKind.ERROR, spec_class.name, None, str(e)))
            return result

        result = ClassReport(spec_class, location, expected)
        name = spec_class.name

        seen: dict[str, str] = {}
        for member in expected:
            if member.proto_name and (other := seen.get(member.proto_name)) is not None:
                result.findings.append(Finding(
                    FindingKind.ERROR, name, member.spec_name,
                    f"has the same proto name as {other} ({member.proto_name}), add a name for one of them to the mapping",
                ))
            seen[member.proto_name] = member.spec_name

        if name in self.baseline.not_generated:
            result.skipped = True
            return result

        definition = self.index.get(location.name)
        if definition is None:
            result.missing = [m for m in expected if not self.baseline.is_not_serialised(name, m.spec_name)]
            result.findings.append(Finding(FindingKind.NEW_CLASS, name, None, f"would generate {location.path}"))
            self._check_collisions(result, set())
            if spec_class.is_enum and not any(_is_unknown(m) for m in expected):
                result.findings.append(Finding(
                    FindingKind.ERROR, name, None,
                    "new enums need an UNKNOWN value in the spec to use as their default (0) value",
                ))
            return result

        if spec_class.is_enum != definition.is_enum:
            kind = "an enum" if spec_class.is_enum else "a message"
            result.findings.append(Finding(FindingKind.ERROR, name, None, f"is {kind} in the spec but not in {definition.path}"))
            return result

        if isinstance(definition.definition, Enum):
            self._compare_enum(result, definition.definition)
            existing = {v.name for v in definition.definition.values} | definition.definition.reserved_names
        else:
            self._compare_message(result, definition)
            existing = {f.name for f in definition.definition.all_fields}
            existing |= {o.name for o in definition.definition.oneofs} | definition.definition.reserved_names
        self._check_collisions(result, existing)
        return result

    @staticmethod
    def _check_collisions(result: ClassReport, existing: set[str]):
        """Errors for members sync would add whose names clash with an existing declaration, or each other."""
        taken = set(existing)
        for member in result.missing:
            names = {member.proto_name}
            if member.nullable:
                names |= {f"{member.proto_name}Null", f"{member.proto_name}Set"}
            if clashes := names & taken:
                result.findings.append(Finding(
                    FindingKind.ERROR, result.spec_class.name, member.spec_name,
                    f"would add {', '.join(sorted(clashes))}, which is already declared, add a name for it to the mapping",
                ))
            taken |= names

    def _compare_enum(self, result: ClassReport, enum: Enum):
        values = {v.name for v in enum.values}
        accounted = set()
        for member in result.expected:
            found = next((c for c in (member.proto_name, *member.candidates) if c in values), None)
            self._record_presence(result, member, found is not None)
            if found:
                accounted.add(found)
        self._record_proto_only(result, sorted(values - accounted))

    def _compare_message(self, result: ClassReport, definition: Definition):
        message = definition.definition
        assert isinstance(message, Message)
        name = result.spec_class.name
        accounted: set[str] = set()
        for member in result.expected:
            actual = self._find_actual(message, member)
            if member.kind == MemberKind.BASE and actual is None and not member.proto_name:
                member.proto_name = derive_alias(member.type.short_name if member.type else "",
                                                 [f.name for f in message.all_fields])
            self._record_presence(result, member, actual is not None)
            if actual is None:
                continue
            accounted_names, signature = actual
            accounted.update(accounted_names)
            expected_signature = member.signature()
            if not member.nullable_explicit:
                signature = signature.removeprefix("nullable ")
                expected_signature = expected_signature.removeprefix("nullable ")
            if member.kind != MemberKind.BASE and signature != expected_signature:
                detail = f"{expected_signature} -> {signature}"
                accepted = self.baseline.type_mismatches.get(name, {}).get(member.spec_name) == detail
                result.findings.append(Finding(FindingKind.TYPE_MISMATCH, name, member.spec_name,
                                               f"spec {expected_signature}, proto {signature}", accepted, detail))

        proto_only = [f.name for f in message.fields if f.name not in accounted]
        proto_only += [o.name for o in message.oneofs if not {f.name for f in o.fields} & accounted]
        self._record_proto_only(result, proto_only)

    def _find_actual(self, message: Message, member: ExpectedMember) -> Optional[tuple[set[str], str]]:
        """The proto field names accounted for by this member, and the signature of the field, if it exists."""
        if member.kind == MemberKind.BASE:
            base = member.type.short_name if member.type else ""
            for f in message.fields:
                if f.type.split(".")[-1] == base and not f.repeated:
                    return {f.name}, base
            return None

        for name in (member.proto_name, *member.candidates):
            if (oneof := message.oneof(name)) is not None:
                arms = {f.name: f for f in oneof.fields}
                null, value = arms.get(f"{name}Null"), arms.get(f"{name}Set")
                if len(arms) == 2 and null is not None and null.type == NULL_VALUE and value is not None:
                    signature = f"nullable {value.type.split('.')[-1]}"
                else:
                    signature = "oneof(" + ", ".join(f"{f.type.split('.')[-1]} {f.name}" for f in oneof.fields) + ")"
                return set(arms) | {oneof.name}, signature
            if (f := message.field(name)) is not None and f.oneof is None:
                prefix = "repeated " if f.repeated else ""
                return {f.name}, f"{prefix}{f.type.split('.')[-1]}"
        return None

    def _record_presence(self, result: ClassReport, member: ExpectedMember, present: bool):
        name = result.spec_class.name
        not_serialised = self.baseline.is_not_serialised(name, member.spec_name)
        if present:
            return
        if not_serialised:
            result.findings.append(Finding(FindingKind.MISSING_MEMBER, name, member.spec_name, "not serialised", True))
            return
        result.missing.append(member)
        result.findings.append(Finding(FindingKind.MISSING_MEMBER, name, member.spec_name,
                                       f"would add {member.kind.value} {member.proto_name}"))

    def _record_proto_only(self, result: ClassReport, names: list[str]):
        name = result.spec_class.name
        for proto_name in names:
            accepted = proto_name in self.baseline.proto_only.get(name, set())
            result.findings.append(Finding(FindingKind.PROTO_ONLY, name, proto_name, "has no spec member", accepted))

    def _aggregate_members(self, aggregate: Aggregate) -> list[SpecClass]:
        claimed = [p for a in self.mapping.aggregates if a is not aggregate and not a.default for p in a.packages]

        def in_packages(spec_class: SpecClass, packages: list[str]) -> bool:
            path = "/".join(spec_class.package)
            return any(path == p or path.startswith(p.rstrip("/") + "/") for p in packages)

        members = []
        for spec_class in self.spec:
            if spec_class.is_enum or spec_class.name in self.baseline.not_generated:
                continue
            if spec_class.name in aggregate.classes:
                members.append(spec_class)
                continue
            if not self.spec.is_concrete(spec_class.name):
                continue
            if not any(self.spec.is_subclass_of(spec_class.name, root) for root in aggregate.roots):
                continue
            if in_packages(spec_class, aggregate.packages) or (aggregate.default and not in_packages(spec_class, claimed)):
                members.append(spec_class)
        return members

    def _aggregate_report(self, aggregate: Aggregate, report: Report) -> AggregateReport:
        result = AggregateReport(aggregate)
        oneof = self._aggregate_oneof(aggregate)
        if oneof is None:
            result.findings.append(Finding(FindingKind.ERROR, aggregate.message, aggregate.oneof,
                                           f"oneof not found in {aggregate.file}"))
            return result
        existing = {f.type.split(".")[-1] for f in oneof.fields if f.type != ANY_TYPE}
        expected = set()
        for spec_class in self._aggregate_members(aggregate):
            location = self.locator.locate(spec_class.name)
            expected.add(location.name)
            if location.name not in existing:
                result.missing.append(location)
                result.findings.append(Finding(FindingKind.AGGREGATE_MISSING, aggregate.message, location.name,
                                               f"would add to {aggregate.file}"))
        for extra in sorted(existing - expected):
            accepted = extra in self.baseline.aggregate_extras.get(aggregate.message, set())
            result.findings.append(Finding(FindingKind.AGGREGATE_EXTRA, aggregate.message, extra,
                                           "is not an expected member", accepted))
        return result

    def _aggregate_oneof(self, aggregate: Aggregate):
        proto_file = self.index.files.get(f"zepben/protobuf/{aggregate.file}")
        message = proto_file.message(aggregate.message) if proto_file else None
        return message.oneof(aggregate.oneof) if message else None

    def _stale_baseline(self, report: Report) -> list[Finding]:
        stale = []

        def add(subject: str, member: Optional[str], detail: str):
            stale.append(Finding(FindingKind.STALE_BASELINE, subject, member, detail))

        for name in sorted(self.baseline.not_generated):
            if name not in report.classes:
                add(name, None, "notGenerated lists a class that isn't in the spec")
            elif self.index.get(self.mapping.proto_class_name(name)) is not None:
                add(name, None, "notGenerated lists a class that has a proto definition")

        current_proto_only_classes = {f.subject for f in report.proto_only_classes}
        for name in sorted(self.baseline.proto_only_classes - current_proto_only_classes):
            add(name, None, "protoOnlyClasses lists a definition that doesn't exist or is now a spec class")

        current = defaultdict(lambda: defaultdict(set))
        for f in report.findings:
            if f.member is not None:
                current[f.kind][f.subject].add(f.member)
        mismatch_details = {(f.subject, f.member): f.key
                            for f in report.findings if f.kind == FindingKind.TYPE_MISMATCH}

        for name, members in sorted(self.baseline.not_serialised.items()):
            for member in sorted(members - current[FindingKind.MISSING_MEMBER][name]):
                add(name, member, "notSerialised lists a member that isn't missing")
        for name, members in sorted(self.baseline.proto_only.items()):
            for member in sorted(members - current[FindingKind.PROTO_ONLY][name]):
                add(name, member, "protoOnly lists a field that doesn't exist or now has a spec member")
        for name, members in sorted(self.baseline.type_mismatches.items()):
            for member, detail in sorted(members.items()):
                if mismatch_details.get((name, member)) != detail:
                    add(name, member, f"typeMismatches lists '{detail}', which no longer applies")
        for name, members in sorted(self.baseline.aggregate_extras.items()):
            for member in sorted(members - current[FindingKind.AGGREGATE_EXTRA][name]):
                add(name, member, "aggregateExtras lists an entry that is no longer unexpected")
        return stale

    def accepted_baseline(self, report: Report) -> Baseline:
        """A baseline accepting every difference in the report, other than errors."""
        baseline = Baseline()
        for f in report.findings:
            if f.kind == FindingKind.NEW_CLASS:
                baseline.not_generated.add(f.subject)
            elif f.kind == FindingKind.PROTO_ONLY_CLASS:
                baseline.proto_only_classes.add(f.subject)
        for name in self.baseline.not_generated:
            if name in report.classes and self.index.get(self.mapping.proto_class_name(name)) is None:
                baseline.not_generated.add(name)
        for f in report.findings:
            if f.member is None or f.subject in baseline.not_generated:
                continue
            if f.kind == FindingKind.MISSING_MEMBER:
                baseline.not_serialised.setdefault(f.subject, set()).add(f.member)
            elif f.kind == FindingKind.PROTO_ONLY:
                baseline.proto_only.setdefault(f.subject, set()).add(f.member)
            elif f.kind == FindingKind.TYPE_MISMATCH:
                baseline.type_mismatches.setdefault(f.subject, {})[f.member] = f.key or ""
            elif f.kind == FindingKind.AGGREGATE_EXTRA:
                baseline.aggregate_extras.setdefault(f.subject, set()).add(f.member)
        return baseline

    # Sync

    def plan(self, report: Report, only: Optional[set[str]] = None) -> dict[str, str]:
        """The new content of every file sync would create or change, keyed by path relative to the proto root."""
        errors = [f for f in report.findings if f.kind == FindingKind.ERROR
                  and (only is None or f.subject in only)]
        if errors:
            raise InvalidYamlError("Cannot sync while there are errors:\n" + "\n".join(f"  {e}" for e in errors))

        inserts: dict[str, list[tuple[int, str]]] = defaultdict(list)
        imports: dict[str, set[str]] = defaultdict(set)
        new_files: dict[str, str] = {}

        for name, class_report in report.classes.items():
            if only is not None and name not in only:
                continue
            if class_report.skipped:
                continue
            definition = self.index.get(class_report.location.name)
            if definition is not None and not class_report.missing:
                continue
            if definition is None:
                new_files[class_report.location.path] = self._render_new_class(class_report)
            elif isinstance(definition.definition, Enum):
                inserts[definition.path].extend(self._enum_inserts(definition, class_report))
            else:
                message_inserts, needed = self._message_inserts(definition, class_report)
                inserts[definition.path].extend(message_inserts)
                imports[definition.path].update(needed)

        for aggregate_report in report.aggregates:
            missing = [m for m in aggregate_report.missing
                       if only is None or self._spec_name(m.name) in only]
            if missing:
                path, aggregate_inserts, needed = self._aggregate_inserts(aggregate_report.aggregate, missing)
                inserts[path].extend(aggregate_inserts)
                imports[path].update(needed)

        changed = dict(new_files)
        for path in sorted(set(inserts) | set(imports)):
            proto_file = self.index.files[path]
            missing_imports = sorted(i for i in imports[path] if i not in proto_file.imports and i != path)
            edits = list(inserts[path])
            if missing_imports:
                edits.append((proto_file.imports_end, "".join(f'\nimport "{i}";' for i in missing_imports)))
            text = proto_file.text
            for position, addition in sorted(edits, key=lambda e: e[0], reverse=True):
                text = text[:position] + addition + text[position:]
            changed[path] = text
        return changed

    def apply(self, changes: dict[str, str]):
        for path, text in changes.items():
            target = self.paths.proto / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)

    def _spec_name(self, proto_name: str) -> str:
        reverse = {v: k for k, v in self.mapping.class_names.items()}
        return reverse.get(proto_name, proto_name)

    def _type_namer(self, package: str):
        def name(type_ref: TypeRef) -> str:
            if type_ref.package is None:
                return type_ref.name
            return relative_type_name(type_ref.package, type_ref.name, package, self.known_packages)
        return name

    def _imports_for(self, members: list[ExpectedMember], own_path: str) -> set[str]:
        result = set()
        for member in members:
            if member.nullable:
                result.add(STRUCT_IMPORT)
            if member.type is not None and member.type.import_path and member.type.import_path != own_path:
                result.add(member.type.import_path)
        return result

    def _next_number(self, definition: Definition) -> int:
        current = definition.definition.max_number
        locked = self.lock.max_number(definition.path, definition.name)
        return max(current, locked if locked is not None else current) + 1

    def _message_inserts(self, definition: Definition, class_report: ClassReport) -> tuple[list[tuple[int, str]], set[str]]:
        message = definition.definition
        assert isinstance(message, Message)
        namer = self._type_namer(definition.package)
        number = self._next_number(definition)
        blocks = []
        for member in class_report.missing:
            text, used = render_field(member, number, namer)
            blocks.append(text)
            number += used
        position = len(definition.file.text[:message.close].rstrip())
        if position <= message.open + 1:
            # Empty message: replace whatever whitespace is between the braces.
            addition = "\n\n" + "\n\n".join(blocks) + "\n\n"
            return [(message.open + 1, addition)], self._imports_for(class_report.missing, definition.path)
        addition = "\n\n" + "\n\n".join(blocks)
        return [(position, addition)], self._imports_for(class_report.missing, definition.path)

    def _enum_inserts(self, definition: Definition, class_report: ClassReport) -> list[tuple[int, str]]:
        enum = definition.definition
        assert isinstance(enum, Enum)
        number = self._next_number(definition)
        blocks = []
        for member in class_report.missing:
            blocks.append(render_enum_value(member, number))
            number += 1
        position = len(definition.file.text[:enum.close].rstrip())
        return [(position, "\n\n" + "\n\n".join(blocks))]

    def _render_new_class(self, class_report: ClassReport) -> str:
        location = class_report.location
        spec_class = class_report.spec_class
        members = class_report.missing
        if spec_class.is_enum:
            unknown = next(m for m in members if _is_unknown(m))
            values = [render_enum_value(unknown, 0)]
            values += [render_enum_value(m, i) for i, m in enumerate((m for m in members if m is not unknown), start=1)]
            return render_file(location.package, [], render_enum(location.name, spec_class.description, values))

        namer = self._type_namer(location.package)
        taken = [m.proto_name for m in members if m.kind != MemberKind.BASE]
        fields = []
        number = 1
        for member in members:
            if member.kind == MemberKind.BASE and not member.proto_name:
                member.proto_name = derive_alias(member.type.short_name if member.type else "", taken)
            text, used = render_field(member, number, namer)
            fields.append(text)
            number += used
        body = render_message(location.name, spec_class.description, fields)
        return render_file(location.package, self._imports_for(members, location.path), body)

    def _aggregate_inserts(self, aggregate: Aggregate, missing: list[Location]) -> tuple[str, list[tuple[int, str]], set[str]]:
        path = f"zepben/protobuf/{aggregate.file}"
        proto_file = self.index.files[path]
        message = proto_file.message(aggregate.message)
        oneof = message.oneof(aggregate.oneof) if message else None
        assert message is not None and oneof is not None
        numbered = [f.number for f in message.all_fields if f.type != ANY_TYPE] + list(message.reserved_numbers)
        locked = self.lock.max_number(path, message.name, frozenset({ANY_TYPE}))
        number = max(numbered + ([locked] if locked is not None else []), default=0) + 1
        entries = [f for f in oneof.fields if f.type != ANY_TYPE]
        if entries:
            position = entries[-1].end
            line_start = proto_file.text.rfind("\n", 0, entries[-1].start) + 1
            indent = proto_file.text[line_start:entries[-1].start]
        else:
            position = len(proto_file.text[:oneof.close].rstrip())
            indent = INDENT * 2
        lines = []
        for location in sorted(missing, key=lambda m: m.name):
            lines.append(f"\n{indent}{location.package}.{location.name} {aggregate_field_name(location.name)} = {number};")
            number += 1
        return path, [(position, "".join(lines))], {m.path for m in missing}


def _is_unknown(member: ExpectedMember) -> bool:
    return upper_snake(member.spec_name) == "UNKNOWN"


def find_repo_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / "spec" / "ewb").is_dir() and (candidate / "proto" / "zepben").is_dir():
            return candidate
    raise FileNotFoundError(f"Could not find the ewb-grpc repository root from {start}")
