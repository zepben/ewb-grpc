#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from conftest import REPO_ROOT
from zepben.codegen.cli import main
from zepben.codegen.proto.engine import FindingKind, Paths, ProtoProject
from zepben.codegen.proto.parser import parse_proto_file

WIRES = Path("spec/ewb/IEC61970/Base/Wires")
CIM = Path("proto/zepben/protobuf/cim")


def _edit_yaml(path: Path, edit):
    data = yaml.safe_load(path.read_text())
    edit(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _write_yaml(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _sync(repo: Path) -> dict[str, str]:
    project = ProtoProject(Paths(repo))
    changes = project.plan(project.report())
    project.apply(changes)
    return changes


def _failures(repo: Path):
    return ProtoProject(Paths(repo)).report().failures


def _compile(repo: Path, tmp_path: Path):
    if shutil.which("protoc") is None:
        pytest.skip("protoc is not installed")
    proto_root = repo / "proto"
    files = [str(p.relative_to(proto_root)) for p in proto_root.rglob("*.proto") if "mapbox" not in p.parts]
    result = subprocess.run(["protoc", "-I", str(proto_root), f"--descriptor_set_out={tmp_path / 'out.pb'}", *files],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_the_repository_protos_match_the_spec():
    report = ProtoProject(Paths(REPO_ROOT)).report()
    assert [str(f) for f in report.failures] == []


def test_unchanged_spec_syncs_nothing(repo_copy):
    assert _sync(repo_copy) == {}


def test_new_members_are_appended_with_the_next_field_numbers(repo_copy, tmp_path):
    def edit(data):
        data["attributes"] = [
            {"name": "designTemperature", "type": "Double", "nullable": True, "description": "Design temperature."},
            {"name": "designPhase", "type": "SinglePhaseKind", "nullable": False, "description": "Design phase."},
        ]
        data["associations"].append({
            "source": "AcLineSegment", "target": "Terminal", "targetCardinality": "0..*",
            "targetName": "widgets", "targetDescription": "Widgets.",
        })
    _edit_yaml(repo_copy / WIRES / "AcLineSegment.yaml", edit)

    original = (repo_copy / CIM / "iec61970/base/wires/AcLineSegment.proto").read_text()
    changes = _sync(repo_copy)
    assert set(changes) == {"zepben/protobuf/cim/iec61970/base/wires/AcLineSegment.proto"}

    text = (repo_copy / CIM / "iec61970/base/wires/AcLineSegment.proto").read_text()
    # Existing content is untouched, everything new is added.
    assert text.replace('import "google/protobuf/struct.proto";\n', "") \
        .replace('import "zepben/protobuf/cim/iec61970/base/wires/SinglePhaseKind.proto";\n', "") \
        .startswith(original[:original.rindex("phaseMRIDs = 5;")])

    message = parse_proto_file(repo_copy / CIM / "iec61970/base/wires/AcLineSegment.proto").message("AcLineSegment")
    assert [(f.name, f.number) for f in message.oneof("designTemperature").fields] == \
        [("designTemperatureNull", 6), ("designTemperatureSet", 7)]
    assert message.field("designPhase").number == 8
    assert message.field("widgetMRIDs").number == 9 and message.field("widgetMRIDs").repeated

    assert [str(f) for f in _failures(repo_copy)] == []
    assert _sync(repo_copy) == {}
    _compile(repo_copy, tmp_path)


def test_numbering_respects_protolock(repo_copy):
    """A number recorded in proto.lock but no longer in the file must not be reused."""
    path = repo_copy / CIM / "iec61970/base/wires/AcLineSegment.proto"
    text = path.read_text()
    path.write_text(text.replace("    repeated string phaseMRIDs = 5;\n", ""))
    _edit_yaml(repo_copy / WIRES / "AcLineSegment.yaml",
               lambda d: d.__setitem__("attributes", [{"name": "x", "type": "Double", "nullable": False}]))
    baseline = repo_copy / "code-gen/proto-baseline.yaml"
    data = yaml.safe_load(baseline.read_text())
    data["notSerialised"]["AcLineSegment"] = ["phases"]
    baseline.write_text(yaml.safe_dump(data))

    _sync(repo_copy)
    message = parse_proto_file(path).message("AcLineSegment")
    assert message.field("x").number == 6


def test_new_enum_values_are_appended(repo_copy):
    _edit_yaml(repo_copy / WIRES / "SinglePhaseKind.yaml",
               lambda d: d["attributes"].append({"name": "superPhase", "type": "enum", "description": "Super."}))
    _sync(repo_copy)
    enum = parse_proto_file(repo_copy / CIM / "iec61970/base/wires/SinglePhaseKind.proto").enum("SinglePhaseKind")
    assert (enum.values[-1].name, enum.values[-1].number) == ("SINGLE_PHASE_KIND_SUPER_PHASE", 10)


def test_new_classes_generate_files_and_aggregate_entries(repo_copy, tmp_path):
    package = repo_copy / "spec/ewb/Extensions/IEC61970/Base/Gizmos"
    _write_yaml(package / "GizmoKind.yaml", {
        "name": "GizmoKind", "type": "enum", "description": "[ZBEX] Kinds of gizmo.",
        "attributes": [
            {"name": "bigGizmo", "type": "enum", "description": "[ZBEX] A big one."},
            {"name": "UNKNOWN", "type": "enum", "description": "[ZBEX] Unknown."},
        ],
    })
    _write_yaml(package / "Gizmo.yaml", {
        "name": "Gizmo", "description": "[ZBEX] A gizmo.\n\nIt does gizmo things.", "ancestors": ["Conductor"],
        "attributes": [
            {"name": "kind", "type": "GizmoKind", "nullable": False, "description": "[ZBEX] The kind."},
            {"name": "installedAt", "type": "DateTime", "nullable": True, "description": "[ZBEX] Installed."},
            {"name": "labels", "type": "String list", "description": "[ZBEX] Labels."},
        ],
        "associations": [{
            "source": "Gizmo", "target": "Substation", "targetCardinality": "0..1", "targetName": "substation",
            "targetDescription": "[ZBEX] The substation.",
        }],
    })

    changes = _sync(repo_copy)
    gizmo_path = "zepben/protobuf/cim/extensions/iec61970/base/gizmos/Gizmo.proto"
    assert set(changes) == {gizmo_path, "zepben/protobuf/cim/extensions/iec61970/base/gizmos/GizmoKind.proto",
                            "zepben/protobuf/nc/nc-data.proto"}

    gizmo = parse_proto_file(repo_copy / "proto" / gizmo_path)
    assert gizmo.package == "zepben.protobuf.cim.extensions.iec61970.base.gizmos"
    message = gizmo.message("Gizmo")
    assert [(f.name, f.type, f.number) for f in message.fields] == [
        ("cd", "cim.iec61970.base.wires.Conductor", 1),
        ("kind", "GizmoKind", 2),
        ("labels", "string", 5),
        ("substationMRID", "string", 6),
    ]
    assert [f.number for f in message.oneof("installedAt").fields] == [3, 4]
    assert "google/protobuf/timestamp.proto" in gizmo.imports

    kind = parse_proto_file(repo_copy / "proto/zepben/protobuf/cim/extensions/iec61970/base/gizmos/GizmoKind.proto")
    assert [(v.name, v.number) for v in kind.enum("GizmoKind").values] == \
        [("GIZMO_KIND_UNKNOWN", 0), ("GIZMO_KIND_BIG_GIZMO", 1)]

    nc = parse_proto_file(repo_copy / "proto/zepben/protobuf/nc/nc-data.proto")
    entries = nc.message("NetworkIdentifiable").oneof("identifiable").fields
    gizmo_entry = next(f for f in entries if f.name == "gizmo")
    assert gizmo_entry.type == "zepben.protobuf.cim.extensions.iec61970.base.gizmos.Gizmo"
    assert gizmo_entry.number == max(f.number for f in entries if f.name != "other" and f is not gizmo_entry) + 1
    assert entries[-1].name == "other"
    assert gizmo_path in nc.imports

    assert [str(f) for f in _failures(repo_copy)] == []
    _compile(repo_copy, tmp_path)


def test_new_enums_need_an_unknown_value(repo_copy):
    _write_yaml(repo_copy / "spec/ewb/IEC61970/Base/Wires/NoDefaultKind.yaml", {
        "name": "NoDefaultKind", "type": "enum", "attributes": [{"name": "a", "type": "enum"}],
    })
    project = ProtoProject(Paths(repo_copy))
    report = project.report()
    assert any(f.kind == FindingKind.ERROR and f.subject == "NoDefaultKind" for f in report.failures)
    with pytest.raises(Exception, match="UNKNOWN"):
        project.plan(report)


def test_members_with_the_same_proto_name_are_an_error(repo_copy):
    _edit_yaml(repo_copy / WIRES / "SinglePhaseKind.yaml", lambda d: d["attributes"].extend([
        {"name": "fooBar", "type": "enum"}, {"name": "FOO_BAR", "type": "enum"},
    ]))
    failures = _failures(repo_copy)
    assert any(f.kind == FindingKind.ERROR and f.subject == "SinglePhaseKind" for f in failures)


def test_not_serialised_members_are_not_added(repo_copy):
    # Terminal.currentPhases is in the spec but intentionally not in the proto.
    assert _sync(repo_copy) == {}
    text = (repo_copy / CIM / "iec61970/base/core/Terminal.proto").read_text()
    assert "currentPhases" not in text


def test_type_mismatches_and_stale_baseline_entries_fail(repo_copy):
    _edit_yaml(repo_copy / WIRES / "AcLineSegmentPhase.yaml", lambda d: [
        a.__setitem__("type", "Boolean") for a in d["attributes"] if a["name"] == "sequenceNumber"
    ])
    baseline = repo_copy / "code-gen/proto-baseline.yaml"
    data = yaml.safe_load(baseline.read_text())
    data["protoOnly"]["UsagePoint"].append("doesNotExist")
    baseline.write_text(yaml.safe_dump(data))

    failures = _failures(repo_copy)
    kinds = {(f.kind, f.subject, f.member) for f in failures}
    assert (FindingKind.TYPE_MISMATCH, "AcLineSegmentPhase", "sequenceNumber") in kinds
    assert (FindingKind.STALE_BASELINE, "UsagePoint", "doesNotExist") in kinds


def test_cli_check_and_write_baseline(repo_copy, capsys):
    assert main(["--repo", str(repo_copy), "proto", "check"]) == 0

    _edit_yaml(repo_copy / WIRES / "SinglePhaseKind.yaml",
               lambda d: d["attributes"].append({"name": "superPhase", "type": "enum"}))
    assert main(["--repo", str(repo_copy), "proto", "check"]) == 1
    assert "SINGLE_PHASE_KIND_SUPER_PHASE" in capsys.readouterr().out

    assert main(["--repo", str(repo_copy), "proto", "check", "--write-baseline"]) == 0
    assert main(["--repo", str(repo_copy), "proto", "check"]) == 0
    assert yaml.safe_load((repo_copy / "code-gen/proto-baseline.yaml").read_text())["notSerialised"]["SinglePhaseKind"] \
        == ["superPhase"]


def test_cli_sync_dry_run_writes_nothing(repo_copy, capsys):
    _edit_yaml(repo_copy / WIRES / "SinglePhaseKind.yaml",
               lambda d: d["attributes"].append({"name": "superPhase", "type": "enum"}))
    path = repo_copy / CIM / "iec61970/base/wires/SinglePhaseKind.proto"
    before = path.read_text()
    assert main(["--repo", str(repo_copy), "proto", "sync", "--dry-run"]) == 0
    assert "+    SINGLE_PHASE_KIND_SUPER_PHASE = 10;" in capsys.readouterr().out
    assert path.read_text() == before


def test_aggregate_numbering_respects_protolock(repo_copy):
    """An aggregate entry recorded in proto.lock but no longer in the file must not have its number reused."""
    path = repo_copy / "proto/zepben/protobuf/cc/cc-data.proto"
    text = path.read_text()
    tariff = "        zepben.protobuf.cim.iec61968.customers.Tariff tariff = 5;\n"
    assert tariff in text
    path.write_text(text.replace(tariff, ""))
    _write_yaml(repo_copy / "spec/ewb/IEC61968/Customers/Discount.yaml", {
        "name": "Discount", "description": "A discount.", "ancestors": ["Document"],
    })
    baseline = repo_copy / "code-gen/proto-baseline.yaml"
    data = yaml.safe_load(baseline.read_text())
    data["notGenerated"].append("Tariff")
    baseline.write_text(yaml.safe_dump(data))

    _sync(repo_copy)
    entries = parse_proto_file(path).message("CustomerIdentifiable").oneof("identifiable").fields
    assert next(f for f in entries if f.name == "discount").number == 6


def test_new_classes_without_members_are_generated(repo_copy, tmp_path):
    _write_yaml(repo_copy / "spec/ewb/IEC61970/Base/Wires/Empty.yaml", {"name": "Empty", "description": "Nothing."})
    _write_yaml(repo_copy / "spec/ewb/IEC61970/Base/Wires/UsesEmpty.yaml", {
        "name": "UsesEmpty", "description": "Embeds an empty.",
        "attributes": [{"name": "empty", "type": "Empty", "nullable": False}],
    })
    changes = _sync(repo_copy)
    assert "zepben/protobuf/cim/iec61970/base/wires/Empty.proto" in changes
    assert parse_proto_file(repo_copy / CIM / "iec61970/base/wires/Empty.proto").message("Empty").fields == []
    assert [str(f) for f in _failures(repo_copy)] == []
    _compile(repo_copy, tmp_path)


def test_definitions_whose_spec_class_was_deleted_are_reported(repo_copy):
    (repo_copy / "spec/ewb/IEC61968/Common/ElectronicAddress.yaml").unlink()
    failures = _failures(repo_copy)
    assert any(f.kind == FindingKind.PROTO_ONLY_CLASS and f.subject == "ElectronicAddress" for f in failures)


def test_new_names_that_clash_with_existing_declarations_are_an_error(repo_copy):
    # The existing `email1` oneof already declares `email1Set`.
    _edit_yaml(repo_copy / "spec/ewb/IEC61968/Common/ElectronicAddress.yaml", lambda d: d["attributes"].append(
        {"name": "email1Set", "type": "String", "nullable": True}
    ))
    project = ProtoProject(Paths(repo_copy))
    report = project.report()
    assert any(f.kind == FindingKind.ERROR and f.member == "email1Set" for f in report.failures)
    with pytest.raises(Exception, match="email1Set"):
        project.plan(report)


@pytest.mark.parametrize("change", [
    lambda text: text.replace("google.protobuf.NullValue email1Null = 1;", ""),
    lambda text: text.replace("google.protobuf.NullValue email1Null = 1;",
                              "google.protobuf.NullValue email1Null = 1;\n        int32 email1Other = 99;"),
])
def test_malformed_nullable_oneofs_are_a_type_mismatch(repo_copy, change):
    path = repo_copy / "proto/zepben/protobuf/cim/iec61968/common/ElectronicAddress.proto"
    text = path.read_text()
    assert "google.protobuf.NullValue email1Null = 1;" in text
    path.write_text(change(text))
    failures = _failures(repo_copy)
    assert any(f.kind == FindingKind.TYPE_MISMATCH and f.subject == "ElectronicAddress" and f.member == "email1"
               for f in failures)


def test_reserved_names_are_not_reused(repo_copy):
    path = repo_copy / CIM / "iec61970/base/wires/AcLineSegment.proto"
    text = path.read_text()
    path.write_text(text.replace("    repeated string phaseMRIDs = 5;\n", '    reserved 5;\n    reserved "phaseMRIDs";\n'))
    project = ProtoProject(Paths(repo_copy))
    report = project.report()
    assert any(f.kind == FindingKind.ERROR and f.member == "phases" for f in report.failures)
    with pytest.raises(Exception, match="phaseMRIDs"):
        project.plan(report)


def test_reserved_enum_names_are_not_reused(repo_copy):
    path = repo_copy / CIM / "iec61970/base/wires/SinglePhaseKind.proto"
    path.write_text(path.read_text().replace("enum SinglePhaseKind {", 'enum SinglePhaseKind {\n    reserved "SINGLE_PHASE_KIND_SUPER";'))
    _edit_yaml(repo_copy / WIRES / "SinglePhaseKind.yaml",
               lambda d: d["attributes"].append({"name": "super", "type": "enum"}))
    assert any(f.kind == FindingKind.ERROR and f.member == "super" for f in _failures(repo_copy))
