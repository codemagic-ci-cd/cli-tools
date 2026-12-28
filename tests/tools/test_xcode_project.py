from __future__ import annotations

import json
import pathlib
from typing import Dict
from typing import List
from unittest import mock

import pytest

from codemagic.models import BundleIdDetector
from codemagic.tools.xcode_project import XcodeProject
from codemagic.tools.xcode_project import XcodeProjectException

MOCKS_DIR = pathlib.Path(__file__).parent.parent / "mocks"
APP_PROJECT = MOCKS_DIR / "App.xcodeproj"
TOOLS_PROJECT = MOCKS_DIR / "Tools.xcodeproj"  # Has only an aggregate target without Bundle ID


@pytest.fixture
def mock_xcodebuild():
    build_settings: Dict[pathlib.Path, Dict[str, str]] = {}

    def show_build_settings(cmd: List[str], **_kwargs) -> bytes:
        xcode_project = pathlib.Path(cmd[cmd.index("-project") + 1])
        return json.dumps([{"buildSettings": build_settings[xcode_project]}]).encode()

    with mock.patch.object(BundleIdDetector, "_can_use_xcodebuild", return_value=True), mock.patch(
        "subprocess.check_output",
        side_effect=show_build_settings,
    ):
        yield build_settings


def test_detect_bundle_id_with_project_without_bundle_id(mock_xcodebuild):
    mock_xcodebuild[APP_PROJECT] = {"PRODUCT_BUNDLE_IDENTIFIER": "com.example.app"}
    mock_xcodebuild[TOOLS_PROJECT] = {"PRODUCT_NAME": "Tools"}

    bundle_id = XcodeProject().detect_bundle_id([APP_PROJECT, TOOLS_PROJECT], should_print=False)

    assert bundle_id == "com.example.app"


def test_detect_bundle_id_does_not_choose_test_target_bundle_id(mock_xcodebuild):
    mock_xcodebuild[APP_PROJECT] = {"PRODUCT_BUNDLE_IDENTIFIER": ""}

    with pytest.raises(XcodeProjectException, match="Unable to detect Bundle ID"):
        XcodeProject().detect_bundle_id([APP_PROJECT], should_print=False)
