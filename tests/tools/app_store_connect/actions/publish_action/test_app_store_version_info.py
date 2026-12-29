import dataclasses
import json
import pathlib
from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import List
from typing import Optional
from unittest import mock

import pytest

from codemagic.apple.resources import Platform
from codemagic.tools import AppStoreConnect
from codemagic.tools.app_store_connect.arguments import AppStoreVersionInfo
from codemagic.tools.app_store_connect.arguments import Types


def _mock_ipa(version: str, is_for_tvos: bool = False) -> mock.MagicMock:
    return mock.MagicMock(version=version, is_for_tvos=lambda: is_for_tvos, is_for_visionos=lambda: False)


def _publish(
    app_store_connect: AppStoreConnect,
    packages: List[mock.MagicMock],
    **options,
) -> List[AppStoreVersionInfo]:
    """
    Publish given packages and return the version info that was used for the App Store submission of each package
    """
    submitted_infos: List[AppStoreVersionInfo] = []

    def submit_to_app_store(app_store_version_info: AppStoreVersionInfo, **_kwargs):
        submitted_infos.append(dataclasses.replace(app_store_version_info))

    with mock.patch.multiple(
        app_store_connect,
        _get_publishing_application_packages=mock.MagicMock(return_value=packages),
        _publish_application_package=mock.DEFAULT,
        _get_uploaded_build_application=mock.DEFAULT,
        _get_uploaded_build=mock.DEFAULT,
        wait_until_build_is_processed=mock.DEFAULT,
        _submit_to_app_store=mock.MagicMock(side_effect=submit_to_app_store),
    ):
        app_store_connect.publish([pathlib.Path("*.ipa")], submit_to_app_store=True, **options)

    return submitted_infos


@pytest.mark.parametrize(
    ("version_info", "version_string", "expected_version"),
    [
        (None, None, "1.2.3"),
        (None, "3.0", "3.0"),
        ({"copyright": "2008 Acme Inc."}, None, "1.2.3"),
        ({"version_string": None}, None, "1.2.3"),
        ({"version_string": "2.0"}, None, "2.0"),
        ({"version_string": "2.0"}, "3.0", "3.0"),
    ],
)
def test_version_string(
    mock_app_store_connect: AppStoreConnect,
    version_info: Optional[Dict[str, str]],
    version_string: Optional[str],
    expected_version: str,
):
    (submitted_info,) = _publish(
        mock_app_store_connect,
        [_mock_ipa("1.2.3")],
        version_string=version_string,
        app_store_version_info=Types.AppStoreVersionInfoArgument(json.dumps(version_info)) if version_info else None,
    )
    assert submitted_info.version_string == expected_version


def test_package_specific_values_are_not_shared(mock_app_store_connect: AppStoreConnect):
    submitted_infos = _publish(
        mock_app_store_connect,
        [_mock_ipa("1.2.3", is_for_tvos=True), _mock_ipa("4.5.6")],
        app_store_version_info=Types.AppStoreVersionInfoArgument('{"copyright": "2008 Acme Inc."}'),
    )
    assert submitted_infos == [
        AppStoreVersionInfo(platform=Platform.TV_OS, copyright="2008 Acme Inc.", version_string="1.2.3"),
        AppStoreVersionInfo(platform=Platform.IOS, copyright="2008 Acme Inc.", version_string="4.5.6"),
    ]


@pytest.mark.parametrize(
    ("earliest_release_date", "expected_date"),
    [
        (None, datetime(2100, 11, 10, 14, tzinfo=timezone.utc)),
        (datetime(2100, 12, 24, 10, tzinfo=timezone.utc), datetime(2100, 12, 24, 10, tzinfo=timezone.utc)),
    ],
)
def test_earliest_release_date(
    mock_app_store_connect: AppStoreConnect,
    earliest_release_date: Optional[datetime],
    expected_date: datetime,
):
    (submitted_info,) = _publish(
        mock_app_store_connect,
        [_mock_ipa("1.2.3")],
        earliest_release_date=earliest_release_date,
        app_store_version_info=Types.AppStoreVersionInfoArgument(
            '{"earliest_release_date": "2100-11-10T14:00:00+00:00"}',
        ),
    )
    assert submitted_info.earliest_release_date == expected_date


def test_given_version_info_is_not_changed(mock_app_store_connect: AppStoreConnect):
    version_info = AppStoreVersionInfo(platform=Platform.IOS, copyright="2008 Acme Inc.")
    original_version_info = dataclasses.replace(version_info)

    _publish(
        mock_app_store_connect,
        [_mock_ipa("1.2.3", is_for_tvos=True)],
        copyright="2100 Acme Inc.",
        app_store_version_info=version_info,
    )

    assert version_info == original_version_info
