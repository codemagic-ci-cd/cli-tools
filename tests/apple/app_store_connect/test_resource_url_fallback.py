from __future__ import annotations

from unittest import mock

import pytest

from codemagic.apple.app_store_connect.apps import Apps
from codemagic.apple.app_store_connect.builds import Builds
from codemagic.apple.app_store_connect.provisioning import BundleIds
from codemagic.apple.app_store_connect.provisioning import Profiles
from codemagic.apple.app_store_connect.versioning import AppStoreVersions
from codemagic.apple.resources import LinkedResourceData
from codemagic.apple.resources import ResourceId
from codemagic.apple.resources import ResourceType

API_URL = "https://api.appstoreconnect.apple.com/v1"


def _make_client() -> mock.MagicMock:
    client = mock.MagicMock()
    client.API_URL = API_URL
    client.paginate.return_value = []
    client.session.get.return_value.json.return_value = {"data": None}
    return client


@pytest.mark.parametrize(
    "manager_cls, method_name, resource_type, expected_path, uses_paginate",
    [
        (Apps, "list_builds", ResourceType.APPS, "/apps/res-123/builds", True),
        (Apps, "list_pre_release_versions", ResourceType.APPS, "/apps/res-123/preReleaseVersions", True),
        (Apps, "list_beta_app_localizations", ResourceType.APPS, "/apps/res-123/betaAppLocalizations", False),
        (Apps, "read_beta_app_review_detail", ResourceType.APPS, "/apps/res-123/betaAppReviewDetail", False),
        (Builds, "read_app", ResourceType.BUILDS, "/builds/res-123/app", False),
        (Builds, "read_app_store_version", ResourceType.BUILDS, "/builds/res-123/appStoreVersion", False),
        (Builds, "read_pre_release_version", ResourceType.BUILDS, "/builds/res-123/preReleaseVersion", False),
        (Builds, "read_beta_detail", ResourceType.BUILDS, "/builds/res-123/buildBetaDetail", False),
        (
            AppStoreVersions,
            "read_app_store_version_submission",
            ResourceType.APP_STORE_VERSIONS,
            "/appStoreVersions/res-123/appStoreVersionSubmission",
            False,
        ),
        (
            AppStoreVersions,
            "list_app_store_version_localizations",
            ResourceType.APP_STORE_VERSIONS,
            "/appStoreVersions/res-123/appStoreVersionLocalizations",
            True,
        ),
        (BundleIds, "list_profile_ids", ResourceType.BUNDLE_ID, "/bundleIds/res-123/relationships/profiles", True),
        (BundleIds, "list_profiles", ResourceType.BUNDLE_ID, "/bundleIds/res-123/profiles", True),
        (
            BundleIds,
            "list_capability_ids",
            ResourceType.BUNDLE_ID,
            "/bundleIds/res-123/relationships/bundleIdCapabilities",
            True,
        ),
        (
            BundleIds,
            "list_capabilities",
            ResourceType.BUNDLE_ID,
            "/bundleIds/res-123/bundleIdCapabilities",
            True,
        ),
        (Profiles, "read_bundle_id", ResourceType.PROFILES, "/profiles/res-123/bundleId", False),
        (
            Profiles,
            "get_bundle_id_resource_id",
            ResourceType.PROFILES,
            "/profiles/res-123/relationships/bundleId",
            False,
        ),
        (Profiles, "list_certificates", ResourceType.PROFILES, "/profiles/res-123/certificates", True),
        (
            Profiles,
            "list_certificate_ids",
            ResourceType.PROFILES,
            "/profiles/res-123/relationships/certificates",
            True,
        ),
        (Profiles, "list_devices", ResourceType.PROFILES, "/profiles/res-123/devices", True),
        (Profiles, "list_device_ids", ResourceType.PROFILES, "/profiles/res-123/relationships/devices", True),
    ],
)
@pytest.mark.parametrize("use_resource_object", [True, False])
def test_fallback_url_uses_resource_id(
    manager_cls,
    method_name,
    resource_type,
    expected_path,
    uses_paginate,
    use_resource_object,
):
    client = _make_client()
    if not uses_paginate:
        client.session.get.side_effect = RuntimeError("stop-after-url")

    manager = manager_cls(client)
    arg = (
        LinkedResourceData({"id": "res-123", "type": resource_type.value})
        if use_resource_object
        else ResourceId("res-123")
    )

    if uses_paginate:
        getattr(manager, method_name)(arg)
        assert client.paginate.call_args.args[0] == f"{API_URL}{expected_path}"
    else:
        with pytest.raises(RuntimeError, match="stop-after-url"):
            getattr(manager, method_name)(arg)
        assert client.session.get.call_args.args[0] == f"{API_URL}{expected_path}"
