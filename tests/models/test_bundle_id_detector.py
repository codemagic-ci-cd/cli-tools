from __future__ import annotations

import json
import pathlib
from unittest import mock

from codemagic.models import BundleIdDetector


def test_detect_falls_back_to_project_when_xcodebuild_returns_no_bundle_ids():
    detector = BundleIdDetector(pathlib.Path("App.xcodeproj"), "MyApp", "Release")
    xcodebuild_output = json.dumps([{"buildSettings": {"TARGET_NAME": "MyApp"}}]).encode()

    with mock.patch.object(BundleIdDetector, "_can_use_xcodebuild", return_value=True), mock.patch(
        "subprocess.check_output",
        return_value=xcodebuild_output,
    ), mock.patch.object(
        BundleIdDetector,
        "_detect_from_project",
        return_value=iter(["com.example.project"]),
    ) as mock_detect_from_project:
        result = detector.detect()

    assert result == ["com.example.project"]
    mock_detect_from_project.assert_called_once()


def test_detect_uses_xcodebuild_results_when_present():
    detector = BundleIdDetector(pathlib.Path("App.xcodeproj"), "MyApp", "Release")
    xcodebuild_output = json.dumps(
        [{"buildSettings": {"PRODUCT_BUNDLE_IDENTIFIER": "com.example.xcodebuild"}}],
    ).encode()

    with mock.patch.object(BundleIdDetector, "_can_use_xcodebuild", return_value=True), mock.patch(
        "subprocess.check_output",
        return_value=xcodebuild_output,
    ), mock.patch.object(
        BundleIdDetector,
        "_detect_from_project",
    ) as mock_detect_from_project:
        result = detector.detect()

    assert result == ["com.example.xcodebuild"]
    mock_detect_from_project.assert_not_called()


def test_detect_uses_project_when_xcodebuild_unavailable():
    detector = BundleIdDetector(pathlib.Path("App.xcodeproj"), "MyApp", "Release")

    with mock.patch.object(BundleIdDetector, "_can_use_xcodebuild", return_value=False), mock.patch.object(
        BundleIdDetector,
        "_detect_from_project",
        return_value=iter(["com.example.project"]),
    ) as mock_detect_from_project:
        result = detector.detect()

    assert result == ["com.example.project"]
    mock_detect_from_project.assert_called_once()
