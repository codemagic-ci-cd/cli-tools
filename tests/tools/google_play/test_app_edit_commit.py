from __future__ import annotations

import pathlib
from typing import Callable
from typing import Iterator
from unittest import mock

import pytest

from codemagic.google.errors import GoogleHttpError
from codemagic.google.resources.google_play import AppEdit
from codemagic.google.resources.google_play import Bundle
from codemagic.google.resources.google_play import ChangesInReviewBehavior
from codemagic.google.resources.google_play import ExpansionFileType
from codemagic.google.services.google_play import EditsService
from codemagic.tools import GooglePlay
from codemagic.tools.google_play.errors import GooglePlayError

PACKAGE_NAME = "com.example.app"
EDIT = AppEdit(id="mock-edit-id", expiryTimeSeconds="10")


@pytest.fixture
def google_play() -> Iterator[GooglePlay]:
    google_play = GooglePlay({"type": "service_account"})
    with mock.patch.object(google_play, "client") as mock_client, mock.patch.object(google_play, "printer"):
        mock_client.edits.create.return_value = EDIT
        yield google_play


@pytest.fixture
def application_package() -> mock.Mock:
    return mock.Mock(**{"get_package_name.return_value": PACKAGE_NAME, "get_text_summary.return_value": "Summary"})


def upload_apk(google_play: GooglePlay, package: mock.Mock, **kwargs):
    return google_play.upload_apk(pathlib.Path("app.apk"), apk_package=package, **kwargs)


def upload_bundle(google_play: GooglePlay, package: mock.Mock, **kwargs):
    return google_play.upload_bundle(pathlib.Path("app.aab"), aab_package=package, **kwargs)


def upload_deobfuscation_file(google_play: GooglePlay, _package: mock.Mock, **kwargs):
    return google_play.upload_deobfuscation_file(PACKAGE_NAME, pathlib.Path("mapping.txt"), 1, **kwargs)


def upload_expansion_file(google_play: GooglePlay, _package: mock.Mock, **kwargs):
    return google_play.upload_expansion_file(PACKAGE_NAME, pathlib.Path("main.obb"), 1, **kwargs)


def reference_expansion_file(google_play: GooglePlay, _package: mock.Mock, **kwargs):
    return google_play.reference_expansion_file(PACKAGE_NAME, 2, 1, ExpansionFileType.MAIN, **kwargs)


write_actions = pytest.mark.parametrize(
    "action, client_method",
    [
        (upload_apk, "apks.upload"),
        (upload_bundle, "bundles.upload"),
        (upload_deobfuscation_file, "deobfuscation_files.upload"),
        (upload_expansion_file, "expansion_files.upload"),
        (reference_expansion_file, "expansion_files.update"),
    ],
)


def get_client_calls(google_play: GooglePlay):
    return [name for name, _args, _kwargs in google_play.client.mock_calls]  # type: ignore


@write_actions
def test_created_edit_is_committed(
    action: Callable,
    client_method: str,
    google_play: GooglePlay,
    application_package: mock.Mock,
):
    action(google_play, application_package)

    assert get_client_calls(google_play) == ["edits.create", client_method, "edits.commit"]
    google_play.client.edits.commit.assert_called_once_with(
        EDIT,
        package_name=PACKAGE_NAME,
        changes_not_sent_for_review=None,
        changes_in_review_behavior=ChangesInReviewBehavior.ERROR_IF_IN_REVIEW,
    )


@write_actions
def test_created_edit_commit_options(
    action: Callable,
    client_method: str,
    google_play: GooglePlay,
    application_package: mock.Mock,
):
    action(
        google_play,
        application_package,
        changes_not_sent_for_review=True,
        cancel_in_review=True,
    )

    assert get_client_calls(google_play) == ["edits.create", client_method, "edits.commit"]
    google_play.client.edits.commit.assert_called_once_with(
        EDIT,
        package_name=PACKAGE_NAME,
        changes_not_sent_for_review=True,
        changes_in_review_behavior=ChangesInReviewBehavior.CANCEL_IN_REVIEW_AND_SUBMIT,
    )


@write_actions
def test_given_edit_is_not_committed_or_deleted(
    action: Callable,
    client_method: str,
    google_play: GooglePlay,
    application_package: mock.Mock,
):
    action(google_play, application_package, edit=EDIT)

    assert get_client_calls(google_play) == [client_method]


@write_actions
def test_created_edit_is_deleted_when_action_fails(
    action: Callable,
    client_method: str,
    google_play: GooglePlay,
    application_package: mock.Mock,
):
    google_play.client.configure_mock(**{f"{client_method}.side_effect": GoogleHttpError("Action failed")})

    with pytest.raises(GooglePlayError, match="Action failed"):
        action(google_play, application_package)

    assert get_client_calls(google_play) == ["edits.create", client_method, "edits.delete"]


@write_actions
def test_created_edit_is_deleted_when_commit_fails(
    action: Callable,
    client_method: str,
    google_play: GooglePlay,
    application_package: mock.Mock,
):
    google_play.client.edits.commit.side_effect = GoogleHttpError("Commit failed")

    with mock.patch.object(google_play, "logger") as mock_logger, pytest.raises(GooglePlayError, match="Commit failed"):
        action(google_play, application_package)

    assert get_client_calls(google_play) == ["edits.create", client_method, "edits.commit", "edits.delete"]
    logged_messages = [call.args[0] for call in mock_logger.info.call_args_list]
    assert not any("Uploaded" in message or "Updated" in message for message in logged_messages)
    google_play.printer.print_resource.assert_not_called()


def test_commit_error_is_preserved_when_delete_also_fails(
    google_play: GooglePlay,
    application_package: mock.Mock,
):
    google_play.client.edits.commit.side_effect = GoogleHttpError("Commit failed")
    google_play.client.edits.delete.side_effect = GoogleHttpError("Delete failed")

    with mock.patch.object(google_play, "logger") as mock_logger, pytest.raises(GooglePlayError, match="Commit failed"):
        upload_bundle(google_play, application_package)

    assert get_client_calls(google_play) == ["edits.create", "bundles.upload", "edits.commit", "edits.delete"]
    assert any("Failed to delete app edit" in str(call.args[0]) for call in mock_logger.warning.call_args_list)


def test_delete_error_is_raised_when_no_prior_error(google_play: GooglePlay):
    google_play.client.bundles.list.return_value = []
    google_play.client.edits.delete.side_effect = GoogleHttpError("Delete failed")

    with pytest.raises(GooglePlayError, match="Delete failed"):
        google_play.list_bundles(PACKAGE_NAME)


def test_publish_bundle_commits_once(google_play: GooglePlay, application_package: mock.Mock):
    google_play.client.bundles.upload.return_value = Bundle(versionCode=1, sha1="sha1", sha256="sha256")

    with mock.patch(
        "codemagic.tools.google_play.action_groups.bundles_action_group.AabPackage",
        return_value=application_package,
    ):
        google_play.publish_bundle(pathlib.Path("app.aab"), "internal")

    assert get_client_calls(google_play) == ["edits.create", "bundles.upload", "tracks.update", "edits.commit"]
    google_play.client.edits.commit.assert_called_once_with(
        EDIT,
        PACKAGE_NAME,
        changes_not_sent_for_review=None,
        changes_in_review_behavior=None,
    )


def test_publish_bundle_error_if_in_review(google_play: GooglePlay, application_package: mock.Mock):
    google_play.client.bundles.upload.return_value = Bundle(versionCode=1, sha1="sha1", sha256="sha256")

    with mock.patch(
        "codemagic.tools.google_play.action_groups.bundles_action_group.AabPackage",
        return_value=application_package,
    ):
        google_play.publish_bundle(pathlib.Path("app.aab"), "internal", error_if_in_review=True)

    google_play.client.edits.commit.assert_called_once_with(
        EDIT,
        PACKAGE_NAME,
        changes_not_sent_for_review=None,
        changes_in_review_behavior=ChangesInReviewBehavior.ERROR_IF_IN_REVIEW,
    )


def test_publish_apk_commits_once(google_play: GooglePlay, application_package: mock.Mock):
    google_play.client.apks.upload.return_value = mock.Mock(versionCode=1)

    with mock.patch(
        "codemagic.tools.google_play.action_groups.apks_action_group.ApkPackage",
        return_value=application_package,
    ):
        google_play.publish_apk(
            pathlib.Path("app.apk"),
            "internal",
            proguard_mapping_path=pathlib.Path("mapping.txt"),
            main_expansion_file_path=pathlib.Path("main.obb"),
            patch_expansion_file_path=pathlib.Path("patch.obb"),
        )

    assert get_client_calls(google_play) == [
        "edits.create",
        "apks.upload",
        "deobfuscation_files.upload",
        "expansion_files.upload",
        "expansion_files.upload",
        "tracks.update",
        "edits.commit",
    ]
    google_play.client.edits.commit.assert_called_once_with(
        EDIT,
        PACKAGE_NAME,
        changes_not_sent_for_review=None,
        changes_in_review_behavior=None,
    )


def test_publish_apk_error_if_in_review(google_play: GooglePlay, application_package: mock.Mock):
    google_play.client.apks.upload.return_value = mock.Mock(versionCode=1)

    with mock.patch(
        "codemagic.tools.google_play.action_groups.apks_action_group.ApkPackage",
        return_value=application_package,
    ):
        google_play.publish_apk(pathlib.Path("app.apk"), "internal", error_if_in_review=True)

    google_play.client.edits.commit.assert_called_once_with(
        EDIT,
        PACKAGE_NAME,
        changes_not_sent_for_review=None,
        changes_in_review_behavior=ChangesInReviewBehavior.ERROR_IF_IN_REVIEW,
    )


def test_set_track_release_error_if_in_review(google_play: GooglePlay):
    google_play.set_track_release(PACKAGE_NAME, "internal", ["1"], error_if_in_review=True)

    google_play.client.edits.commit.assert_called_once_with(
        EDIT,
        PACKAGE_NAME,
        changes_not_sent_for_review=None,
        changes_in_review_behavior=ChangesInReviewBehavior.ERROR_IF_IN_REVIEW,
    )


def test_edits_service_commit_passes_changes_in_review_behavior():
    mock_google_service = mock.Mock()
    mock_google_service.edits.return_value.commit.return_value.execute.return_value = {
        "id": EDIT.id,
        "expiryTimeSeconds": EDIT.expiryTimeSeconds,
    }
    service = EditsService(mock_google_service)

    service.commit(
        EDIT,
        PACKAGE_NAME,
        changes_not_sent_for_review=True,
        changes_in_review_behavior=ChangesInReviewBehavior.ERROR_IF_IN_REVIEW,
    )

    mock_google_service.edits.return_value.commit.assert_called_once_with(
        packageName=PACKAGE_NAME,
        editId=EDIT.id,
        changesNotSentForReview=True,
        changesInReviewBehavior="ERROR_IF_IN_REVIEW",
    )


@pytest.mark.parametrize(
    "list_action, client_method",
    [
        (GooglePlay.list_apks, "apks.list"),
        (GooglePlay.list_bundles, "bundles.list"),
        (GooglePlay.list_tracks, "tracks.list"),
    ],
)
def test_created_edit_is_deleted_after_reading(list_action: Callable, client_method: str, google_play: GooglePlay):
    google_play.client.configure_mock(**{f"{client_method}.return_value": []})

    list_action(google_play, PACKAGE_NAME)

    assert get_client_calls(google_play) == ["edits.create", client_method, "edits.delete"]
