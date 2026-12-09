#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
import json

import pytest

from conftest import REPO_ROOT
from zepben.codegen.proto.index import ProtoIndex
from zepben.codegen.proto.parser import ProtoParseError, parse_proto

PROTO_ROOT = REPO_ROOT / "proto"


@pytest.fixture(scope="module")
def index() -> ProtoIndex:
    return ProtoIndex(PROTO_ROOT)


def test_parses_every_proto_in_the_repo(index):
    assert len(index.files) == len(list(PROTO_ROOT.rglob("*.proto")))


def test_field_numbers_match_protolock(index):
    """protolock is an independent parser, so agreeing with it on every field is a good check of ours."""
    with open(PROTO_ROOT / "zepben" / "proto.lock") as f:
        lock = json.load(f)

    checked = 0
    for definition in lock["definitions"]:
        path = "zepben/" + definition["protopath"].replace(":/:", "/")
        proto_file = index.files[path]
        for locked in definition["def"].get("messages") or []:
            message = proto_file.message(locked["name"])
            assert message is not None, f"{path} {locked['name']}"
            expected = {(f["name"], f["id"], f.get("oneof_parent")) for f in locked.get("fields") or []}
            actual = {(f.name, f.number, f.oneof) for f in message.all_fields}
            assert actual == expected, f"{path} {locked['name']}"
            checked += 1
        # Nested enums are recorded as `Outer.Inner`, and only top level definitions matter to dobby.
        for locked in [e for e in definition["def"].get("enums") or [] if "." not in e["name"]]:
            enum = proto_file.enum(locked["name"])
            assert enum is not None, f"{path} {locked['name']}"
            expected = {(f["name"], f.get("integer", 0)) for f in locked.get("enum_fields") or []}
            assert {(v.name, v.number) for v in enum.values} == expected, f"{path} {locked['name']}"
            checked += 1
    assert checked > 200


def test_offsets_point_at_the_source():
    text = """
syntax = "proto3";
package a.b;

import "x/y.proto";

/** Doc. */
message Foo {
    /** Field doc. */
    repeated string bar = 1;
    oneof baz {
        google.protobuf.NullValue bazNull = 2;
        double bazSet = 3;
    }
    reserved 7, 9 to 11;
}

enum Kind {
    KIND_UNKNOWN = 0;
    KIND_OTHER = 4;
}
"""
    proto_file = parse_proto(text)
    assert proto_file.package == "a.b"
    assert proto_file.imports == ["x/y.proto"]
    assert text[:proto_file.imports_end].endswith('import "x/y.proto";')

    message = proto_file.message("Foo")
    assert text[message.open] == "{" and text[message.close] == "}"
    bar = message.field("bar")
    assert bar.repeated and bar.doc == "/** Field doc. */"
    assert text[bar.start:bar.end] == "repeated string bar = 1;"
    assert message.oneof("baz").fields[1].type == "double"
    assert message.max_number == 11

    enum = proto_file.enum("Kind")
    assert [(v.name, v.number) for v in enum.values] == [("KIND_UNKNOWN", 0), ("KIND_OTHER", 4)]
    assert enum.max_number == 4


def test_unterminated_message_is_an_error():
    with pytest.raises(ProtoParseError):
        parse_proto("message Foo {\n string bar = 1;\n")
