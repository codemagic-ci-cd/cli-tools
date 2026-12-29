import dataclasses
import pathlib
from typing import Dict
from typing import List
from unittest import mock

from codemagic.apple.resources import Locale
from codemagic.apple.resources import Platform
from codemagic.tools import AppStoreConnect
from codemagic.tools.app_store_connect.arguments import AppStoreVersionInfo
from codemagic.tools.app_store_connect.arguments import AppStoreVersionLocalizationInfo
from codemagic.tools.app_store_connect.arguments import Types


@mock.patch("codemagic.tools.AppStoreConnect.api_client")
def test_localizations_are_not_shared_between_packages(
    mock_api_client: mock.MagicMock,
    mock_app_store_connect: AppStoreConnect,
):
    tvos_ipa = mock.MagicMock(version="1.0", is_for_tvos=lambda: True, is_for_visionos=lambda: False)
    ios_ipa = mock.MagicMock(version="2.0", is_for_tvos=lambda: False, is_for_visionos=lambda: False)
    localizations: Dict[Platform, List[AppStoreVersionLocalizationInfo]] = {Platform.TV_OS: [], Platform.IOS: []}

    def ensure_app_store_version(_app, _build, app_store_version_info: AppStoreVersionInfo):
        return mock.MagicMock(attributes=mock.MagicMock(platform=app_store_version_info.platform))

    def save_localization(_localization_id, _app, app_store_version, localization: AppStoreVersionLocalizationInfo):
        localizations[app_store_version.attributes.platform].append(dataclasses.replace(localization))

    mock_api_client.builds.read_with_include.return_value = (mock.MagicMock(), mock.MagicMock())

    with mock.patch.multiple(
        mock_app_store_connect,
        _get_publishing_application_packages=mock.MagicMock(return_value=[tvos_ipa, ios_ipa]),
        _publish_application_package=mock.DEFAULT,
        _get_uploaded_build_application=mock.DEFAULT,
        _get_uploaded_build=mock.DEFAULT,
        wait_until_build_is_processed=mock.DEFAULT,
        _ensure_app_store_version=mock.MagicMock(side_effect=ensure_app_store_version),
        _is_first_app_store_version=lambda _app, platform: platform is Platform.TV_OS,
        _create_or_update_app_store_version_localization=mock.MagicMock(side_effect=save_localization),
        _create_review_submission=mock.DEFAULT,
        create_review_submission_item=mock.DEFAULT,
        confirm_review_submission=mock.DEFAULT,
    ):
        mock_app_store_connect.publish(
            [pathlib.Path("*.ipa")],
            submit_to_app_store=True,
            description="Description",
            app_store_version_localizations=Types.AppStoreVersionLocalizationInfoArgument(
                '[{"locale": "en-GB", "whats_new": "Fixes"}]',
            ),
        )

    # Release notes are not allowed for the first release, but this must affect only the tvOS version
    assert localizations == {
        Platform.TV_OS: [
            AppStoreVersionLocalizationInfo(locale=Locale.EN_GB),
            AppStoreVersionLocalizationInfo(description="Description"),
        ],
        Platform.IOS: [
            AppStoreVersionLocalizationInfo(locale=Locale.EN_GB, whats_new="Fixes"),
            AppStoreVersionLocalizationInfo(description="Description"),
        ],
    }
