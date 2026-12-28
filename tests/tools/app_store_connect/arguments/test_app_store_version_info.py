import json
from argparse import ArgumentTypeError
from datetime import datetime
from datetime import timezone

import pytest

from codemagic.apple.resources import Platform
from codemagic.apple.resources import ReleaseType
from codemagic.tools.app_store_connect.arguments import AppStoreVersionInfo
from codemagic.tools.app_store_connect.arguments import Types


def test_all_fields():
    argument = Types.AppStoreVersionInfoArgument(
        json.dumps(
            {
                "platform": "MAC_OS",
                "copyright": "2008 Acme Inc.",
                "version_string": "1.0.8",
                "release_type": "SCHEDULED",
                "earliest_release_date": "2100-11-10T14:00:00+00:00",
            },
        ),
    )
    assert argument.value == AppStoreVersionInfo(
        platform=Platform.MAC_OS,
        copyright="2008 Acme Inc.",
        version_string="1.0.8",
        release_type=ReleaseType.SCHEDULED,
        earliest_release_date=datetime(2100, 11, 10, 14, tzinfo=timezone.utc),
    )


@pytest.mark.parametrize("raw_value", ["{}", '{"earliest_release_date": null}'])
def test_no_earliest_release_date(raw_value):
    assert Types.AppStoreVersionInfoArgument(raw_value).value == AppStoreVersionInfo(platform=Platform.IOS)


@pytest.mark.parametrize(
    "earliest_release_date",
    [
        "tomorrow",
        "2021-11-10T14:00:00+00:00",  # In the past
        "2100-11-10T14:30:00+00:00",  # Minutes are not allowed
    ],
)
def test_invalid_earliest_release_date(earliest_release_date):
    with pytest.raises(ArgumentTypeError, match='Invalid "earliest_release_date" in App Store version info'):
        Types.AppStoreVersionInfoArgument(json.dumps({"earliest_release_date": earliest_release_date}))


@pytest.mark.parametrize("field", ["version_string", "earliest_release_date", "copyright"])
@pytest.mark.parametrize("value", [2.0, False, [], {}])
def test_non_string_version_info(field, value):
    with pytest.raises(ArgumentTypeError, match=f'Invalid "{field}" in App Store version info'):
        Types.AppStoreVersionInfoArgument(json.dumps({field: value}))


@pytest.mark.parametrize("value", [None, ""])
def test_optional_version_strings(value):
    raw_value = json.dumps({"version_string": value, "copyright": value})
    info = Types.AppStoreVersionInfoArgument(raw_value).value
    assert info.version_string == value
    assert info.copyright == value
