#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.
import shutil
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def repo_copy(tmp_path: Path) -> Path:
    """A scratch copy of the parts of the repository dobby reads and writes."""
    shutil.copytree(REPO_ROOT / "spec" / "ewb", tmp_path / "spec" / "ewb")
    shutil.copytree(REPO_ROOT / "proto", tmp_path / "proto")
    (tmp_path / "code-gen").mkdir()
    for name in ("proto-mapping.yaml", "proto-baseline.yaml"):
        shutil.copy(REPO_ROOT / "code-gen" / name, tmp_path / "code-gen" / name)
    return tmp_path
