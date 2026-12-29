from __future__ import annotations

import json
import pathlib
from typing import Optional
from unittest import mock

import pytest

from codemagic.models import BundleIdDetector

MOCKS_DIR = pathlib.Path(__file__).parent.parent / "mocks"
APP_PROJECT = MOCKS_DIR / "App.xcodeproj"
TOOLS_PROJECT = MOCKS_DIR / "Tools.xcodeproj"  # Has only an aggregate target without Bundle ID


def _mock_xcodebuild(bundle_id: Optional[str]):
    build_settings = {"TARGET_NAME": "App"}
    if bundle_id is not None:
        build_settings["PRODUCT_BUNDLE_IDENTIFIER"] = bundle_id
    xcodebuild_output = json.dumps([{"buildSettings": build_settings, "target": "App"}]).encode()
    return mock.patch("subprocess.check_output", return_value=xcodebuild_output)


@pytest.fixture
def xcodebuild_available():
    with mock.patch.object(BundleIdDetector, "_can_use_xcodebuild", return_value=True):
        yield


@pytest.fixture
def xcodebuild_unavailable():
    with mock.patch.object(BundleIdDetector, "_can_use_xcodebuild", return_value=False):
        yield


@pytest.mark.usefixtures("xcodebuild_available")
def test_detect_uses_xcodebuild_results():
    with _mock_xcodebuild("com.example.xcodebuild"):
        assert BundleIdDetector(APP_PROJECT, None, None).detect() == ["com.example.xcodebuild"]


@pytest.mark.usefixtures("xcodebuild_available")
@pytest.mark.parametrize("xcode_project", [APP_PROJECT, TOOLS_PROJECT])
@pytest.mark.parametrize("xcodebuild_bundle_id", [None, ""])
def test_detect_does_not_read_project_when_xcodebuild_has_no_bundle_id(xcode_project, xcodebuild_bundle_id):
    with _mock_xcodebuild(xcodebuild_bundle_id):
        assert BundleIdDetector(xcode_project, None, None).detect() == []


@pytest.mark.usefixtures("xcodebuild_unavailable")
@pytest.mark.parametrize(
    ("target_name", "config_name", "expected_bundle_ids"),
    [
        ("App", "Debug", ["com.example.app.debug"]),
        ("App", "Release", ["com.example.app"]),
        ("App", None, ["com.example.app.debug", "com.example.app"]),
        ("AppTests", "Release", ["com.example.appTests"]),
    ],
)
def test_detect_reads_project_when_xcodebuild_is_unavailable(target_name, config_name, expected_bundle_ids):
    assert BundleIdDetector(APP_PROJECT, target_name, config_name).detect() == expected_bundle_ids
