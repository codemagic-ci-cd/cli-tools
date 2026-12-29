import pathlib
from typing import Any
from typing import Dict
from unittest import mock

import pytest

from codemagic.apple.resources import Locale
from codemagic.apple.resources import Platform
from codemagic.apple.resources import ReleaseType
from codemagic.tools import AppStoreConnect
from codemagic.tools.app_store_connect.arguments import AppStoreVersionLocalizationInfo
from codemagic.tools.app_store_connect.arguments import Types


def test_app_store_submission(mock_app_store_connect: AppStoreConnect):
    mock_ipa = mock.MagicMock(version="1.2.3", is_for_tvos=lambda: False, is_for_visionos=lambda: False)
    mock_build = mock.MagicMock(id="mock-build-id")

    with mock.patch.object(
        mock_app_store_connect,
        "_get_publishing_application_packages",
        return_value=[mock_ipa],
    ), mock.patch.object(
        mock_app_store_connect,
        "_publish_application_package",
    ), mock.patch.object(
        mock_app_store_connect,
        "_get_uploaded_build_application",
        return_value=mock.MagicMock(),
    ), mock.patch.object(
        mock_app_store_connect,
        "_get_uploaded_build",
        return_value=mock_build,
    ), mock.patch.object(
        mock_app_store_connect,
        "wait_until_build_is_processed",
    ), mock.patch.object(
        mock_app_store_connect,
        "submit_to_app_store",
    ) as mock_submit_to_app_store:
        mock_app_store_connect.publish(
            [pathlib.Path("path/to/application.ipa")],
            submit_to_app_store=True,
            release_type=ReleaseType.MANUAL,
            app_store_version_localizations=Types.AppStoreVersionLocalizationInfoArgument(
                raw_value='[{"locale":"en-GB", "whats_new":"U.K. notes"}, {"locale":"fi","whats_new":"Finnish notes"}]',
            ),
        )

    mock_submit_to_app_store.assert_called_once_with(
        "mock-build-id",
        max_build_processing_wait=0,
        app_store_version_info=None,
        app_store_version_localizations=[
            AppStoreVersionLocalizationInfo(locale=Locale.EN_GB, whats_new="U.K. notes"),
            AppStoreVersionLocalizationInfo(locale=Locale.FI, whats_new="Finnish notes"),
        ],
        cancel_previous_submissions=False,
        copyright=None,
        description=None,
        disable_phased_release=None,
        earliest_release_date=None,
        enable_phased_release=None,
        keywords=None,
        locale=None,
        marketing_url=None,
        platform=Platform.IOS,
        promotional_text=None,
        release_type=ReleaseType.MANUAL,
        support_url=None,
        version_string="1.2.3",
        whats_new=None,
    )


@pytest.mark.parametrize(
    ("publish_kwargs", "wait_for_beta_details"),
    [
        ({"submit_to_app_store": True}, False),
        ({"submit_to_testflight": True}, True),
        ({"beta_group_names": ["Testers"]}, True),
        ({"submit_to_app_store": True, "submit_to_testflight": True}, True),
        ({"submit_to_app_store": True, "beta_group_names": ["Testers"]}, True),
    ],
)
def test_publish_waits_for_beta_details_only_for_testflight(
    mock_app_store_connect: AppStoreConnect,
    publish_kwargs: Dict[str, Any],
    wait_for_beta_details: bool,
):
    mock_ipa = mock.MagicMock(version="1.2.3", is_for_tvos=lambda: False, is_for_visionos=lambda: False)
    mock_build = mock.MagicMock(id="mock-build-id")

    with mock.patch.multiple(
        mock_app_store_connect,
        _get_publishing_application_packages=mock.Mock(return_value=[mock_ipa]),
        _publish_application_package=mock.DEFAULT,
        _assert_app_has_testflight_information=mock.DEFAULT,
        _get_uploaded_build_application=mock.DEFAULT,
        _get_uploaded_build=mock.Mock(return_value=mock_build),
        add_build_to_beta_groups=mock.DEFAULT,
        submit_to_testflight=mock.DEFAULT,
        submit_to_app_store=mock.DEFAULT,
    ), mock.patch.object(
        mock_app_store_connect,
        "wait_until_build_is_processed",
    ) as mock_wait_until_build_is_processed:
        mock_app_store_connect.publish(
            [pathlib.Path("path/to/application.ipa")],
            max_build_processing_wait=5,
            **publish_kwargs,
        )

    mock_wait_until_build_is_processed.assert_called_once_with(
        mock_build,
        5,
        wait_for_beta_details=wait_for_beta_details,
    )
