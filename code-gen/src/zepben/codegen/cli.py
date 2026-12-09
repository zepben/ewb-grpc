#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""
Command line entry point for dobby.

    dobby proto check [--write-baseline]   Report differences between spec/ewb and proto/.
    dobby proto sync [--dry-run] [CLASS..] Add what the spec has, and the protos don't, to the protos.
    dobby kotlin --sdk-jvm PATH [...]      Generate stubs in the JVM SDK.
"""
from __future__ import annotations

import argparse
import difflib
import sys
from pathlib import Path
from typing import Optional

from zepben.codegen.generators import InvalidYamlError
from zepben.codegen.proto.engine import FindingKind, Paths, ProtoProject, SYNCABLE, find_repo_root


def _repo(args) -> Path:
    return Path(args.repo).resolve() if args.repo else find_repo_root(Path.cwd())


def proto_check(args) -> int:
    paths = Paths(_repo(args))
    project = ProtoProject(paths)
    report = project.report()

    if args.write_baseline:
        errors = [f for f in report.findings if f.kind == FindingKind.ERROR]
        for error in errors:
            print(error, file=sys.stderr)
        project.accepted_baseline(report).dump(paths.baseline)
        print(f"Wrote {paths.baseline}")
        return 1 if errors else 0

    failures = report.failures
    if args.verbose:
        for finding in report.findings:
            if finding.accepted:
                print(f"accepted {finding}")
    for finding in failures:
        print(finding)

    if not failures:
        accepted = sum(1 for f in report.findings if f.accepted)
        print(f"proto definitions match the spec ({accepted} accepted differences in {paths.baseline.name}).")
        return 0

    syncable = sum(1 for f in failures if f.kind in SYNCABLE)
    print(f"\n{len(failures)} difference(s) between the spec and the protos.", file=sys.stderr)
    if syncable:
        print(f"{syncable} can be fixed by running `dobby proto sync`.", file=sys.stderr)
    print("Anything else needs the spec or protos fixing, a name in proto-mapping.yaml, or accepting with "
          "`dobby proto check --write-baseline`.", file=sys.stderr)
    return 1


def proto_sync(args) -> int:
    paths = Paths(_repo(args))
    project = ProtoProject(paths)
    report = project.report()
    only = set(args.classes) if args.classes else None
    if only is not None:
        unknown = only - set(report.classes)
        if unknown:
            print(f"Not classes in the spec: {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
    try:
        changes = project.plan(report, only)
    except InvalidYamlError as e:
        print(e, file=sys.stderr)
        return 1

    if not changes:
        print("Nothing to sync.")
        return 0

    for path, text in sorted(changes.items()):
        original_path = paths.proto / path
        original = original_path.read_text() if original_path.exists() else ""
        if args.dry_run:
            sys.stdout.writelines(difflib.unified_diff(
                original.splitlines(keepends=True), text.splitlines(keepends=True),
                fromfile=f"a/proto/{path}" if original else "/dev/null", tofile=f"b/proto/{path}",
            ))
        else:
            print(f"{'updated' if original else 'created'} proto/{path}")

    if not args.dry_run:
        project.apply(changes)
        print("\nReview the changes, then update the lock with `protolock commit` from proto/zepben.")
    return 0


def kotlin(args) -> int:
    from zepben.codegen.dobby import Dobby, changed_spec_files

    repo = _repo(args)
    files = list(args.files)
    if args.changed_since:
        files += changed_spec_files(repo, args.changed_since)
    if not files:
        print("No spec files given.", file=sys.stderr)
        return 2
    Dobby(repo, Path(args.sdk_jvm).resolve()).generate(files)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dobby", description="EWB code generator.")
    parser.add_argument("--repo", help="Path to the ewb-grpc repository. Defaults to the one containing the cwd.")
    commands = parser.add_subparsers(dest="command", required=True)

    proto = commands.add_parser("proto", help="Proto definitions.").add_subparsers(dest="proto_command", required=True)

    check = proto.add_parser("check", help="Report differences between the spec and the protos.")
    check.add_argument("--write-baseline", action="store_true",
                       help="Accept every current difference by rewriting proto-baseline.yaml.")
    check.add_argument("-v", "--verbose", action="store_true", help="Also list accepted differences.")
    check.set_defaults(func=proto_check)

    sync = proto.add_parser("sync", help="Add new classes, fields, enum values and aggregate entries to the protos.")
    sync.add_argument("classes", nargs="*", metavar="CLASS", help="Only sync these spec classes.")
    sync.add_argument("--dry-run", action="store_true", help="Print a diff instead of writing files.")
    sync.set_defaults(func=proto_sync)

    kt = commands.add_parser("kotlin", help="Generate stubs in the JVM SDK.")
    kt.add_argument("--sdk-jvm", required=True, help="Path to the ewb-sdk-jvm repository.")
    kt.add_argument("--changed-since", metavar="REF", help="Include spec files changed since this git ref.")
    kt.add_argument("files", nargs="*", help="Spec files relative to spec/ewb.")
    kt.set_defaults(func=kotlin)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
