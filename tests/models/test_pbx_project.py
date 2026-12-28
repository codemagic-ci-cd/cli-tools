from __future__ import annotations

from typing import Any
from typing import Dict
from typing import Optional

import pytest

from codemagic.models import PbxProject


def _make_project_data(
    target_build_settings: Optional[Dict[str, Any]] = None,
    project_build_settings: Optional[Dict[str, Any]] = None,
    config_name: str = "Release",
    project_config_name: str = "Release",
    target_name: str = "MyApp",
) -> Dict[str, Any]:
    target_config: Dict[str, Any] = {"isa": "XCBuildConfiguration", "name": config_name}
    if target_build_settings is not None:
        target_config["buildSettings"] = target_build_settings

    project_config: Dict[str, Any] = {"isa": "XCBuildConfiguration", "name": project_config_name}
    if project_build_settings is not None:
        project_config["buildSettings"] = project_build_settings

    return {
        "objects": {
            "PROJ_ID": {
                "isa": "PBXProject",
                "buildConfigurationList": "PROJ_CONF_LIST",
                "targets": ["TARGET_ID"],
            },
            "TARGET_ID": {
                "isa": "PBXNativeTarget",
                "name": target_name,
                "buildConfigurationList": "TARGET_CONF_LIST",
            },
            "TARGET_CONF_LIST": {
                "isa": "XCConfigurationList",
                "buildConfigurations": ["TARGET_CONF_ID"],
            },
            "PROJ_CONF_LIST": {
                "isa": "XCConfigurationList",
                "buildConfigurations": ["PROJ_CONF_ID"],
            },
            "TARGET_CONF_ID": target_config,
            "PROJ_CONF_ID": project_config,
        },
    }


def test_get_bundle_id_from_target_build_settings():
    data = _make_project_data(
        target_build_settings={"PRODUCT_BUNDLE_IDENTIFIER": "com.example.target"},
        project_build_settings={"PRODUCT_BUNDLE_IDENTIFIER": "com.example.project"},
    )
    project = PbxProject(data)
    assert project.get_bundle_id("MyApp", "Release") == "com.example.target"


def test_get_bundle_id_falls_back_to_project_build_settings():
    data = _make_project_data(
        target_build_settings={"ASSETCATALOG_COMPILER_APPICON_NAME": "AppIcon"},
        project_build_settings={"PRODUCT_BUNDLE_IDENTIFIER": "com.example.project"},
    )
    project = PbxProject(data)
    assert project.get_bundle_id("MyApp", "Release") == "com.example.project"


def test_get_bundle_id_falls_back_when_target_has_no_build_settings():
    data = _make_project_data(
        target_build_settings=None,
        project_build_settings={"PRODUCT_BUNDLE_IDENTIFIER": "com.example.project"},
    )
    project = PbxProject(data)
    assert project.get_bundle_id("MyApp", "Release") == "com.example.project"


def test_get_bundle_id_raises_when_missing_in_both():
    data = _make_project_data(
        target_build_settings={},
        project_build_settings={},
    )
    project = PbxProject(data)
    with pytest.raises(ValueError, match=r"Unable to obtain Bundle ID for target MyApp \[Release\]"):
        project.get_bundle_id("MyApp", "Release")


def test_get_bundle_id_ignores_project_configuration_with_different_name():
    data = _make_project_data(
        target_build_settings={},
        project_build_settings={"PRODUCT_BUNDLE_IDENTIFIER": "com.example.project"},
        project_config_name="Debug",
    )
    project = PbxProject(data)
    with pytest.raises(ValueError, match=r"Unable to obtain Bundle ID for target MyApp \[Release\]"):
        project.get_bundle_id("MyApp", "Release")
