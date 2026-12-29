import time
from typing import Dict
from unittest import mock

import pytest
from requests import ReadTimeout

from codemagic.apple.resources import BuildProcessingState
from codemagic.apple.resources import ExternalBetaState
from codemagic.apple.resources import InternalBetaState
from codemagic.apple.resources import Locale
from codemagic.apple.resources import ResourceId
from codemagic.tools import AppStoreConnect
from codemagic.tools.app_store_connect.action_groups import builds_action_group
from codemagic.tools.app_store_connect.arguments import Types


def _build(processing_state: BuildProcessingState) -> mock.Mock:
    return mock.Mock(id="build-id", attributes=mock.Mock(processingState=processing_state))


def _beta_detail(
    external_state: ExternalBetaState,
    internal_state: InternalBetaState,
) -> mock.Mock:
    return mock.Mock(
        id="beta-detail-id",
        attributes=mock.Mock(
            externalBuildState=external_state,
            internalBuildState=internal_state,
        ),
    )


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


@pytest.mark.parametrize(
    ("external_state", "internal_state"),
    [
        (ExternalBetaState.PROCESSING, InternalBetaState.READY_FOR_BETA_TESTING),
        (ExternalBetaState.READY_FOR_BETA_SUBMISSION, InternalBetaState.PROCESSING),
        (ExternalBetaState.PROCESSING, InternalBetaState.PROCESSING),
    ],
)
def test_wait_until_build_beta_detail_is_processed_waits_for_both_states(
    mock_app_store_connect: AppStoreConnect,
    external_state: ExternalBetaState,
    internal_state: InternalBetaState,
):
    still_processing = _beta_detail(external_state, internal_state)
    completed = _beta_detail(
        ExternalBetaState.READY_FOR_BETA_SUBMISSION,
        InternalBetaState.READY_FOR_BETA_TESTING,
    )
    api_client = mock.Mock()
    api_client.builds.read_beta_detail.side_effect = (still_processing, completed)

    with mock.patch.object(AppStoreConnect, "api_client", new_callable=mock.PropertyMock, return_value=api_client):
        result = mock_app_store_connect._wait_until_build_beta_detail_is_processed(
            _build(BuildProcessingState.VALID),
            processing_started_at=time.time(),
            max_processing_minutes=1,
            retry_wait_seconds=0,
        )

    assert result is completed
    assert api_client.builds.read_beta_detail.call_count == 2


def test_wait_until_build_beta_detail_is_processed_returns_immediately_when_both_done(
    mock_app_store_connect: AppStoreConnect,
):
    completed = _beta_detail(
        ExternalBetaState.READY_FOR_BETA_SUBMISSION,
        InternalBetaState.READY_FOR_BETA_TESTING,
    )
    api_client = mock.Mock()
    api_client.builds.read_beta_detail.return_value = completed

    with mock.patch.object(AppStoreConnect, "api_client", new_callable=mock.PropertyMock, return_value=api_client):
        result = mock_app_store_connect._wait_until_build_beta_detail_is_processed(
            _build(BuildProcessingState.VALID),
            processing_started_at=time.time(),
            max_processing_minutes=1,
            retry_wait_seconds=0,
        )

    assert result is completed
    assert api_client.builds.read_beta_detail.call_count == 1


@pytest.mark.parametrize(
    ("external_state", "internal_state"),
    [
        (ExternalBetaState.PROCESSING, InternalBetaState.READY_FOR_BETA_TESTING),
        (ExternalBetaState.READY_FOR_BETA_SUBMISSION, InternalBetaState.PROCESSING),
    ],
)
def test_wait_until_build_beta_detail_is_processed_times_out_when_one_state_keeps_processing(
    mock_app_store_connect: AppStoreConnect,
    external_state: ExternalBetaState,
    internal_state: InternalBetaState,
):
    api_client = mock.Mock()
    api_client.builds.read_beta_detail.return_value = _beta_detail(external_state, internal_state)

    with mock.patch.object(
        AppStoreConnect,
        "api_client",
        new_callable=mock.PropertyMock,
        return_value=api_client,
    ), mock.patch.object(builds_action_group, "time") as mock_time:
        mock_time.time.side_effect = (0, 30, 60)
        with pytest.raises(IOError, match="beta detail beta-detail-id processing timed out in 1 minutes"):
            mock_app_store_connect._wait_until_build_beta_detail_is_processed(
                _build(BuildProcessingState.VALID),
                processing_started_at=0,
                max_processing_minutes=1,
                retry_wait_seconds=30,
            )

    assert api_client.builds.read_beta_detail.call_count == 2
    assert mock_time.sleep.call_args_list == [mock.call(30), mock.call(30)]


@pytest.mark.parametrize(
    ("wait_kwargs", "expected_beta_detail_reads"),
    [
        ({}, 1),
        ({"wait_for_beta_details": True}, 1),
        ({"wait_for_beta_details": False}, 0),
    ],
)
def test_wait_until_build_is_processed_beta_details(
    mock_app_store_connect: AppStoreConnect,
    wait_kwargs: Dict[str, bool],
    expected_beta_detail_reads: int,
):
    processed_build = _build(BuildProcessingState.VALID)
    api_client = mock.Mock()
    api_client.builds.read.return_value = processed_build
    api_client.builds.read_beta_detail.return_value = _beta_detail(
        ExternalBetaState.READY_FOR_BETA_SUBMISSION,
        InternalBetaState.READY_FOR_BETA_TESTING,
    )

    with mock.patch.object(
        AppStoreConnect,
        "api_client",
        new_callable=mock.PropertyMock,
        return_value=api_client,
    ), mock.patch.object(mock_app_store_connect, "printer"):
        build = mock_app_store_connect.wait_until_build_is_processed(
            _build(BuildProcessingState.PROCESSING),
            max_processing_minutes=1,
            retry_wait_seconds=0,
            **wait_kwargs,
        )

    assert build is processed_build
    assert api_client.builds.read.call_count == 1
    assert api_client.builds.read_beta_detail.call_count == expected_beta_detail_reads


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
