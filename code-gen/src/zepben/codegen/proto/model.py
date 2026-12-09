#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
What the spec says each proto message and enum should contain.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

from zepben.codegen.generators import InvalidYamlError
from zepben.codegen.proto.index import ProtoIndex
from zepben.codegen.proto.mapping import BASE_MEMBER, Mapping
from zepben.codegen.proto.naming import enum_value_candidates, enum_value_name, lower_first, mrid_field_name, \
    spec_package_to_proto
from zepben.codegen.spec import SpecAttribute, SpecClass, Spec

NULL_VALUE = "google.protobuf.NullValue"
STRUCT_IMPORT = "google/protobuf/struct.proto"

SCALAR_TYPES = {
    "Integer": "int32",
    "Long": "int64",
    "Double": "double",
    "Float": "float",
    "String": "string",
    "Boolean": "bool",
}
WELL_KNOWN_TYPES = {
    "DateTime": ("google.protobuf.Timestamp", "google/protobuf/timestamp.proto"),
}


@dataclass(frozen=True)
class TypeRef:
    name: str
    """Scalar type, fully qualified well known type, or the short name of a message or enum."""
    package: Optional[str] = None
    """The package of a message or enum, None for scalars and well known types."""
    import_path: Optional[str] = None

    @property
    def short_name(self) -> str:
        return self.name.split(".")[-1]


@dataclass(frozen=True)
class Location:
    """Where the proto definition of a spec class is, or will be generated."""
    name: str
    package: str
    path: str
    """Relative to the proto root, as used in import statements."""
    exists: bool

    def type_ref(self) -> TypeRef:
        return TypeRef(self.name, self.package, self.path)


class MemberKind(Enum):
    BASE = "base"
    ATTRIBUTE = "attribute"
    ASSOCIATION = "association"
    ENUM_VALUE = "enum value"


@dataclass
class ExpectedMember:
    spec_name: str
    kind: MemberKind
    proto_name: str
    """Field name, oneof name for nullable fields, or enum value name."""
    type: Optional[TypeRef] = None
    repeated: bool = False
    nullable: bool = False
    nullable_explicit: bool = False
    doc: str = ""
    candidates: tuple[str, ...] = ()
    """Other names an existing proto may use for this member."""

    def signature(self) -> str:
        if self.kind == MemberKind.ENUM_VALUE or self.type is None:
            return self.proto_name
        prefix = "repeated " if self.repeated else ("nullable " if self.nullable else "")
        return f"{prefix}{self.type.short_name}"


class Locator:
    """Finds the proto definition for spec classes, falling back to where a new one will be generated."""

    def __init__(self, spec: Spec, index: ProtoIndex, mapping: Mapping):
        self.spec = spec
        self.index = index
        self.mapping = mapping

    def locate(self, spec_name: str) -> Location:
        name = self.mapping.proto_class_name(spec_name)
        if (definition := self.index.get(name)) is not None:
            return Location(name, definition.package, definition.path, True)
        spec_class = self.spec.get(spec_name)
        if spec_class is None:
            raise InvalidYamlError(f"{spec_name} is not a class in the spec or a type in the protos.")
        package = spec_package_to_proto(spec_class.package)
        path = Path(*package.split(".")) / f"{name}.proto"
        return Location(name, package, str(path), False)

    def type_ref(self, spec_type: str) -> TypeRef:
        if (scalar := SCALAR_TYPES.get(spec_type)) is not None:
            return TypeRef(scalar)
        if (well_known := WELL_KNOWN_TYPES.get(spec_type)) is not None:
            return TypeRef(well_known[0], import_path=well_known[1])
        return self.locate(spec_type).type_ref()


def expected_members(spec_class: SpecClass, spec: Spec, locator: Locator, mapping: Mapping,
                     base_aliases: dict[str, str]) -> list[ExpectedMember]:
    if spec_class.is_enum:
        return _expected_enum_values(spec_class, mapping)

    members: list[ExpectedMember] = []
    name = locator.mapping.proto_class_name(spec_class.name)

    if spec_class.base_class:
        base = locator.locate(spec_class.base_class)
        alias = mapping.member_name(spec_class.name, BASE_MEMBER) or base_aliases.get(base.name)
        members.append(ExpectedMember(
            spec_name=BASE_MEMBER,
            kind=MemberKind.BASE,
            proto_name=alias or "",
            type=base.type_ref(),
            doc=f"{base.name} fields for this {name}.",
        ))

    for attribute in spec_class.attributes:
        members.append(_expected_attribute(spec_class, attribute, spec, locator, mapping))

    for association in spec_class.associations:
        target_name = association.target_name
        if not target_name:
            continue
        is_reference = is_referenceable(spec, association.target)
        conventional = mrid_field_name(target_name, association.is_list) if is_reference else target_name
        members.append(ExpectedMember(
            spec_name=target_name,
            kind=MemberKind.ASSOCIATION,
            proto_name=mapping.member_name(spec_class.name, target_name) or conventional,
            type=TypeRef("string") if is_reference else locator.type_ref(association.target),
            repeated=association.is_list,
            doc=association.target_description,
        ))

    return members


def is_referenceable(spec: Spec, class_name: str) -> bool:
    """Classes with an mRID are referenced by it, rather than embedded."""
    return any(a.name == "mRID" for c in spec.ancestry(class_name) for a in c.attributes)


def _expected_attribute(spec_class: SpecClass, attribute: SpecAttribute, spec: Spec, locator: Locator,
                        mapping: Mapping) -> ExpectedMember:
    type_ref = locator.type_ref(attribute.element_type)
    # Only scalar and well known types are wrapped for nullability. Enums use their UNKNOWN value, and messages are
    # already optional.
    wrappable = type_ref.package is None and not attribute.is_list
    if attribute.nullable is None:
        nullable = wrappable
    else:
        nullable = attribute.nullable and wrappable
    return ExpectedMember(
        spec_name=attribute.name,
        kind=MemberKind.ATTRIBUTE,
        proto_name=mapping.member_name(spec_class.name, attribute.name) or attribute.name,
        type=type_ref,
        repeated=attribute.is_list,
        nullable=nullable,
        nullable_explicit=attribute.nullable is not None and wrappable,
        doc=attribute.description,
    )


def _expected_enum_values(spec_class: SpecClass, mapping: Mapping) -> list[ExpectedMember]:
    name = mapping.proto_class_name(spec_class.name)
    members = []
    for attribute in spec_class.attributes:
        override = mapping.member_name(spec_class.name, attribute.name)
        members.append(ExpectedMember(
            spec_name=attribute.name,
            kind=MemberKind.ENUM_VALUE,
            proto_name=override or enum_value_name(name, attribute.name),
            doc=attribute.description,
            candidates=() if override else tuple(enum_value_candidates(name, attribute.name)),
        ))
    return members


def aggregate_field_name(class_name: str) -> str:
    return lower_first(class_name)
