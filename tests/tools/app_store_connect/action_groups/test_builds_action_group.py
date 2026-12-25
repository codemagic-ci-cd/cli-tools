import time
from unittest import mock

from requests import ReadTimeout

from codemagic.apple.resources import BuildProcessingState
from codemagic.apple.resources import Locale
from codemagic.apple.resources import ResourceId
from codemagic.tools import AppStoreConnect
from codemagic.tools.app_store_connect.arguments import Types


def _build(processing_state: BuildProcessingState) -> mock.Mock:
    return mock.Mock(id="build-id", attributes=mock.Mock(processingState=processing_state))


def test_wait_until_build_is_processed_continues_after_timeout(mock_app_store_connect: AppStoreConnect):
    processed_build = _build(BuildProcessingState.VALID)
    api_client = mock.Mock()
    api_client.builds.read.side_effect = (ReadTimeout("Read timed out."), processed_build)

    with mock.patch.object(AppStoreConnect, "api_client", new_callable=mock.PropertyMock, return_value=api_client):
        build = mock_app_store_connect._wait_until_build_is_processed(
            _build(BuildProcessingState.PROCESSING),
            processing_started_at=time.time(),
            max_processing_minutes=1,
            retry_wait_seconds=0,
        )

    assert build is processed_build
    assert api_client.builds.read.call_count == 2


def test_wait_until_build_beta_detail_is_processed_continues_after_timeout(mock_app_store_connect: AppStoreConnect):
    build_beta_detail = mock.Mock()
    api_client = mock.Mock()
    api_client.builds.read_beta_detail.side_effect = (ReadTimeout("Read timed out."), build_beta_detail)

    with mock.patch.object(AppStoreConnect, "api_client", new_callable=mock.PropertyMock, return_value=api_client):
        result = mock_app_store_connect._wait_until_build_beta_detail_is_processed(
            _build(BuildProcessingState.VALID),
            processing_started_at=time.time(),
            max_processing_minutes=1,
            retry_wait_seconds=0,
        )

    assert result is build_beta_detail
    assert api_client.builds.read_beta_detail.call_count == 2


def test_add_beta_test_info_does_not_change_given_localizations(mock_app_store_connect: AppStoreConnect):
    beta_build_localizations = Types.BetaBuildLocalizations('[{"locale": "en-GB", "whats_new": "U.K. notes"}]')

    with mock.patch.object(mock_app_store_connect, "create_beta_build_localization") as mock_create_localization:
        for build_id in (ResourceId("build-1"), ResourceId("build-2")):
            mock_app_store_connect.add_beta_test_info(
                build_id,
                beta_build_localizations=beta_build_localizations,
                locale=Locale.FI,
                whats_new="Finnish notes",
            )

    assert mock_create_localization.mock_calls == [
        mock.call(build_id="build-1", locale=Locale.EN_GB, whats_new="U.K. notes"),
        mock.call(build_id="build-1", locale=Locale.FI, whats_new="Finnish notes"),
        mock.call(build_id="build-2", locale=Locale.EN_GB, whats_new="U.K. notes"),
        mock.call(build_id="build-2", locale=Locale.FI, whats_new="Finnish notes"),
    ]
