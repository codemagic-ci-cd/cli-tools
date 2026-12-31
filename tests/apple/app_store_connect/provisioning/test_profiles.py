import json
import os
import pathlib
from unittest import mock

import pytest

from codemagic.apple.resources import BundleId
from codemagic.apple.resources import Device
from codemagic.apple.resources import LinkedResourceData
from codemagic.apple.resources import Profile
from codemagic.apple.resources import ProfileType
from codemagic.apple.resources import ResourceId
from codemagic.apple.resources import ResourceType
from codemagic.apple.resources import SigningCertificate
from tests.apple.app_store_connect.resource_manager_test_base import ResourceManagerTestsBase

_RESOURCE_MOCKS_DIR = pathlib.Path(__file__).parent.parent.parent / "resources" / "mocks"


@pytest.mark.parametrize("profile_type", [ProfileType.IOS_APP_STORE, ProfileType.IOS_APP_INHOUSE])
def test_create_profile_failure_with_devices(profile_type, app_store_api_client):
    with pytest.raises(ValueError):
        app_store_api_client.profiles.create(
            name="test profile",
            profile_type=profile_type,
            bundle_id=ResourceId("bundle_id_resource_id"),
            certificates=[ResourceId("certificate_resource_id")],
            devices=[ResourceId("device_resource_id")],
        )


@pytest.mark.parametrize("profile_type", [ProfileType.IOS_APP_DEVELOPMENT, ProfileType.IOS_APP_ADHOC])
def test_create_profile_success_with_devices(profile_type, profile_response, app_store_api_client):
    app_store_api_client.session.post = mock.Mock(return_value=profile_response)
    app_store_api_client.profiles.create(
        name="test profile",
        profile_type=profile_type,
        bundle_id=ResourceId("bundle_id_resource_id"),
        certificates=[ResourceId("certificate_resource_id")],
        devices=[ResourceId("device_resource_id")],
    )
    app_store_api_client.session.post.assert_called_once()


@pytest.mark.parametrize(
    "profile_type, device_type",
    [
        (ProfileType.IOS_APP_DEVELOPMENT, "iOS"),
        (ProfileType.IOS_APP_ADHOC, "iOS"),
        (ProfileType.MAC_APP_DEVELOPMENT, "macOS"),
        (ProfileType.MAC_CATALYST_APP_DEVELOPMENT, "macOS"),
        (ProfileType.TVOS_APP_DEVELOPMENT, "tvOS"),
        (ProfileType.TVOS_APP_ADHOC, "tvOS"),
    ],
)
def test_create_profile_failure_without_devices(profile_type, device_type, app_store_api_client):
    with pytest.raises(ValueError) as error_info:
        app_store_api_client.profiles.create(
            name="test profile",
            profile_type=profile_type,
            bundle_id=ResourceId("bundle_id_resource_id"),
            certificates=[ResourceId("certificate_resource_id")],
            devices=None,
        )
    expected_error_msg = (
        f"Cannot create profile: the request does not include any {device_type} testing devices "
        f"while they are required for creating a {profile_type} profile. If the profile creation is automatic, "
        "ensure that at least one suitable testing device is registered on the Apple Developer Portal."
    )
    assert str(error_info.value) == expected_error_msg


def _mock_paginate_by_url(url, **_kwargs):
    if url.endswith("/relationships/certificates"):
        return [{"type": "certificates", "id": "29NU422CRF"}]
    if url.endswith("/certificates"):
        return [json.loads((_RESOURCE_MOCKS_DIR / "certificate.json").read_text())]
    if url.endswith("/relationships/devices"):
        return [{"type": "devices", "id": "8UCFZA68RK"}]
    if url.endswith("/devices"):
        return [json.loads((_RESOURCE_MOCKS_DIR / "device.json").read_text())]
    raise AssertionError(f"Unexpected URL: {url}")


def test_list_certificates_with_profile_uses_related_link(profile_response, app_store_api_client):
    profile = Profile(profile_response.json()["data"])
    app_store_api_client.paginate = mock.Mock(side_effect=_mock_paginate_by_url)

    certificates = app_store_api_client.profiles.list_certificates(profile)

    app_store_api_client.paginate.assert_called_once_with(profile.relationships.certificates.links.related)
    assert len(certificates) == 1
    assert isinstance(certificates[0], SigningCertificate)


def test_list_certificate_ids_with_profile_uses_self_link(profile_response, app_store_api_client):
    profile = Profile(profile_response.json()["data"])
    app_store_api_client.paginate = mock.Mock(side_effect=_mock_paginate_by_url)

    certificate_ids = app_store_api_client.profiles.list_certificate_ids(profile)

    app_store_api_client.paginate.assert_called_once_with(profile.relationships.certificates.links.self)
    assert len(certificate_ids) == 1
    assert isinstance(certificate_ids[0], LinkedResourceData)
    assert certificate_ids[0].id == ResourceId("29NU422CRF")


def test_list_devices_with_profile_uses_related_link(profile_response, app_store_api_client):
    profile = Profile(profile_response.json()["data"])
    app_store_api_client.paginate = mock.Mock(side_effect=_mock_paginate_by_url)

    devices = app_store_api_client.profiles.list_devices(profile)

    app_store_api_client.paginate.assert_called_once_with(profile.relationships.devices.links.related)
    assert len(devices) == 1
    assert isinstance(devices[0], Device)


def test_list_device_ids_with_profile_uses_self_link(profile_response, app_store_api_client):
    profile = Profile(profile_response.json()["data"])
    app_store_api_client.paginate = mock.Mock(side_effect=_mock_paginate_by_url)

    device_ids = app_store_api_client.profiles.list_device_ids(profile)

    app_store_api_client.paginate.assert_called_once_with(profile.relationships.devices.links.self)
    assert len(device_ids) == 1
    assert isinstance(device_ids[0], LinkedResourceData)
    assert device_ids[0].id == ResourceId("8UCFZA68RK")


@pytest.mark.parametrize(
    "method_name, expected_suffix",
    [
        ("list_certificates", "/profiles/253YPL8VY6/certificates"),
        ("list_certificate_ids", "/profiles/253YPL8VY6/relationships/certificates"),
        ("list_devices", "/profiles/253YPL8VY6/devices"),
        ("list_device_ids", "/profiles/253YPL8VY6/relationships/devices"),
    ],
)
def test_list_methods_with_resource_id(method_name, expected_suffix, app_store_api_client):
    app_store_api_client.paginate = mock.Mock(side_effect=_mock_paginate_by_url)

    getattr(app_store_api_client.profiles, method_name)(ResourceId("253YPL8VY6"))

    app_store_api_client.paginate.assert_called_once_with(f"{app_store_api_client.API_URL}{expected_suffix}")


@pytest.mark.skipif(not os.environ.get("RUN_LIVE_API_TESTS"), reason="Live App Store Connect API access")
class ProfilesTest(ResourceManagerTestsBase):
    def test_create(self):
        name = "test profile"
        profile_type = ProfileType.IOS_APP_DEVELOPMENT
        bundle_id_resource_id = ResourceId("F88J43FA9J")
        certificate_id = ResourceId("29NU422CRF")
        device_ids = [ResourceId("D9PW3SW6K2"), ResourceId("8UCFZA68RK")]
        profile = self.api_client.profiles.create(
            name=name,
            profile_type=profile_type,
            bundle_id=bundle_id_resource_id,
            certificates=[certificate_id],
            devices=device_ids,
        )
        assert isinstance(profile, Profile)
        assert profile.attributes.name == name
        assert profile.attributes.profileType is profile_type

    def test_delete(self):
        profile_id = ResourceId("ZK3RZ4B465")
        self.api_client.profiles.delete(profile_id)

    def test_list(self):
        profiles = self.api_client.profiles.list()
        assert len(profiles) > 0
        for profile in profiles:
            assert isinstance(profile, Profile)
            assert profile.type is ResourceType.PROFILES

    def test_read(self):
        profile_id = ResourceId("M7GU3HQ8CZ")
        profile = self.api_client.profiles.read(profile_id)
        assert isinstance(profile, Profile)
        assert profile.id == profile_id
        assert profile.type is ResourceType.PROFILES

    def test_read_bundle_id(self):
        profile_id = ResourceId("M7GU3HQ8CZ")
        bundle_id = self.api_client.profiles.read_bundle_id(profile_id)
        assert isinstance(bundle_id, BundleId)
        assert bundle_id.type is ResourceType.BUNDLE_ID

    def test_get_bundle_id_resource_id(self):
        profile_id = ResourceId("M7GU3HQ8CZ")
        bundle_id = self.api_client.profiles.get_bundle_id_resource_id(profile_id)
        assert isinstance(bundle_id, LinkedResourceData)
        assert bundle_id.type is ResourceType.BUNDLE_ID

    def test_list_certificates(self):
        profile_id = ResourceId("M7GU3HQ8CZ")
        certificates = self.api_client.profiles.list_certificates(profile_id)
        assert len(certificates) > 0
        for certificate in certificates:
            assert isinstance(certificate, SigningCertificate)
            assert certificate.type is ResourceType.CERTIFICATES

    def test_list_certificate_ids(self):
        profile_id = ResourceId("M7GU3HQ8CZ")
        certificates = self.api_client.profiles.list_certificate_ids(profile_id)
        assert len(certificates) > 0
        for certificate in certificates:
            assert isinstance(certificate, LinkedResourceData)
            assert certificate.type is ResourceType.CERTIFICATES

    def test_list_devices(self):
        profile_id = ResourceId("M7GU3HQ8CZ")
        devices = self.api_client.profiles.list_devices(profile_id)
        assert len(devices) > 0
        for device in devices:
            assert isinstance(device, Device)
            assert device.type is ResourceType.DEVICES

    def test_list_device_ids(self):
        profile_id = ResourceId("M7GU3HQ8CZ")
        devices = self.api_client.profiles.list_device_ids(profile_id)
        assert len(devices) > 0
        for device in devices:
            assert isinstance(device, LinkedResourceData)
            assert device.type is ResourceType.DEVICES
