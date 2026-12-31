import json
import os
import pathlib
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from unittest import mock

import pytest

from codemagic.apple.resources import AppStoreVersion
from codemagic.apple.resources import AppStoreVersionLocalization
from codemagic.apple.resources import AppStoreVersionSubmission
from codemagic.apple.resources import Build
from codemagic.apple.resources import Platform
from codemagic.apple.resources import ResourceId
from tests.apple.app_store_connect.resource_manager_test_base import ResourceManagerTestsBase

_RESOURCE_MOCKS_DIR = pathlib.Path(__file__).parent.parent.parent / "resources" / "mocks"


def _mock_app_store_version_response():
    mock_data = json.loads((_RESOURCE_MOCKS_DIR / "app_store_version.json").read_text())
    response = mock.Mock()
    response.json.return_value = {"data": mock_data}
    return response


@pytest.mark.parametrize(
    ("earliest_release_date", "expected_timestamp"),
    [
        (datetime(2100, 11, 10, 14, 0, 0, tzinfo=timezone.utc), "2100-11-10T14:00:00+00:00"),
        (
            datetime(2100, 11, 10, 14, 0, 0, tzinfo=timezone(timedelta(hours=2))),
            "2100-11-10T14:00:00+02:00",
        ),
    ],
)
def test_create_earliest_release_date_without_fractional_seconds(
    app_store_api_client,
    earliest_release_date,
    expected_timestamp,
):
    app_store_api_client.session.post = mock.Mock(return_value=_mock_app_store_version_response())

    app_store_api_client.app_store_versions.create(
        Platform.IOS,
        "2.0.149",
        ResourceId("1481211155"),
        earliest_release_date=earliest_release_date,
    )

    app_store_api_client.session.post.assert_called_once()
    payload = app_store_api_client.session.post.call_args.kwargs["json"]
    assert payload["data"]["attributes"]["earliestReleaseDate"] == expected_timestamp


def test_create_without_earliest_release_date(app_store_api_client):
    app_store_api_client.session.post = mock.Mock(return_value=_mock_app_store_version_response())

    app_store_api_client.app_store_versions.create(
        Platform.IOS,
        "2.0.149",
        ResourceId("1481211155"),
    )

    app_store_api_client.session.post.assert_called_once()
    payload = app_store_api_client.session.post.call_args.kwargs["json"]
    assert "earliestReleaseDate" not in payload["data"]["attributes"]


def test_modify_earliest_release_date_without_fractional_seconds(app_store_api_client):
    app_store_api_client.session.patch = mock.Mock(return_value=_mock_app_store_version_response())

    app_store_api_client.app_store_versions.modify(
        ResourceId("409ebefb-ebd1-4f1a-903d-6ba16e013ebf"),
        earliest_release_date=datetime(2100, 11, 10, 14, 0, 0, tzinfo=timezone.utc),
    )

    app_store_api_client.session.patch.assert_called_once()
    payload = app_store_api_client.session.patch.call_args.kwargs["json"]
    assert payload["data"]["attributes"]["earliestReleaseDate"] == "2100-11-10T14:00:00+00:00"


@pytest.mark.skipif(not os.environ.get("RUN_LIVE_API_TESTS"), reason="Live App Store Connect API access")
class AppStoreVersionsTest(ResourceManagerTestsBase):
    def test_read(self):
        app_store_version_id = ResourceId("409ebefb-ebd1-4f1a-903d-6ba16e013ebf")
        app_store_version = self.api_client.app_store_versions.read(app_store_version_id)
        assert isinstance(app_store_version, AppStoreVersion)
        assert app_store_version.id == app_store_version_id

    def test_read_app_store_version_submission(self):
        app_store_version_id = ResourceId("409ebefb-ebd1-4f1a-903d-6ba16e013ebf")
        app_store_version_submission = self.api_client.app_store_versions.read_app_store_version_submission(
            app_store_version_id,
        )
        assert isinstance(app_store_version_submission, AppStoreVersionSubmission)
        assert app_store_version_submission.id == "409ebefb-ebd1-4f1a-903d-6ba16e013ebf"

    def test_create(self):
        app_id = ResourceId("1481211155")
        build_id = ResourceId("650e6f10-5310-4533-a213-090f35436279")
        app_store_version = self.api_client.app_store_versions.create(
            Platform.IOS,
            "2.0.149",
            app_id,
            build_id,
        )
        assert isinstance(app_store_version, AppStoreVersion)

    def test_delete(self):
        app_store_version_id = ResourceId("409ebefb-ebd1-4f1a-903d-6ba16e013ebf")
        self.api_client.app_store_versions.delete(app_store_version_id)

    def test_read_build(self):
        app_store_version_id = ResourceId("409ebefb-ebd1-4f1a-903d-6ba16e013ebf")
        build = self.api_client.app_store_versions.read_build(app_store_version_id)
        assert isinstance(build, Build)
        assert build.id == ResourceId("9d967d5e-4946-432f-a111-1fd94949820b")

    def test_list_app_store_version_localizations(self):
        app_store_version_id = ResourceId("409ebefb-ebd1-4f1a-903d-6ba16e013ebf")
        app_store_version_localizations = self.api_client.app_store_versions.list_app_store_version_localizations(
            app_store_version_id,
        )
        for app_store_version_localization in app_store_version_localizations:
            assert isinstance(app_store_version_localization, AppStoreVersionLocalization)
            print(app_store_version_localization.json())
