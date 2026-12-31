import pytest
from packaging.version import Version

from codemagic.models.simulator import Runtime


@pytest.mark.parametrize(
    "raw_runtime_name, expected_runtime_version",
    [
        ("com.apple.CoreSimulator.SimRuntime.tvOS-14-0-2", "14.0.2"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-14-0", "14.0"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-12-4", "12.4"),
        ("com.apple.CoreSimulator.SimRuntime.watchOS-7-0-1-1", "7.0.1.1"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-13-2", "13.2"),
        ("com.apple.CoreSimulator.SimRuntime.xrOS-1-0", "1.0"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4", "27.2"),
        ("com.apple.CoreSimulator.SimRuntime.iOS 10.2.3", "10.2.3"),
        ("iOS 14.2.1", "14.2.1"),
        ("iOS 14.", "14"),
        ("iPhone Xr Max iOS 14.2.1", "14.2.1"),
        ("iOS 14.2.1 iPhone Xr Max ", "14.2.1"),
    ],
)
def test_get_runtime_version(raw_runtime_name, expected_runtime_version):
    runtime_version = Runtime(raw_runtime_name).runtime_version
    assert runtime_version == Version(expected_runtime_version)


@pytest.mark.parametrize(
    "raw_runtime_name, expected_runtime_name",
    [
        ("com.apple.CoreSimulator.SimRuntime.tvOS-14-0-2", "tvOS"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-14-0", "iOS"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-12-4", "iOS"),
        ("com.apple.CoreSimulator.SimRuntime.watchOS-7-0-1-1", "watchOS"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-13-2", "iOS"),
        ("com.apple.CoreSimulator.SimRuntime.xrOS-1-0", "visionOS"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4", "iOS"),
        ("iOS 13.2", "iOS"),
        ("com.example.Something.watchOS 1.2.3", "watchOS"),
    ],
)
def test_get_runtime_name(raw_runtime_name, expected_runtime_name):
    runtime_name = Runtime(raw_runtime_name).runtime_name
    assert runtime_name is Runtime.Name(expected_runtime_name)


def test_get_invalid_runtime_name():
    raw_runtime_name = "not-a-valid-runtime"
    with pytest.raises(ValueError) as exception_info:
        _ = Runtime(raw_runtime_name).runtime_name
    error = exception_info.value
    assert str(error) == f"Invalid runtime '{raw_runtime_name}'"


@pytest.mark.parametrize(
    "raw_runtime_name, expected_pretty_name",
    [
        ("com.apple.CoreSimulator.SimRuntime.tvOS-14-0-2", "tvOS 14.0.2"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-14-0", "iOS 14.0"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-12-4", "iOS 12.4"),
        ("com.apple.CoreSimulator.SimRuntime.watchOS-7-0-1-1", "watchOS 7.0.1.1"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-13-2", "iOS 13.2"),
        ("com.apple.CoreSimulator.SimRuntime.xrOS-1-0", "visionOS 1.0"),
        ("com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4", "iOS 27.2"),
        ("com.apple.CoreSimulator.SimRuntime.iOS 10.2.3", "iOS 10.2.3"),
        ("iOS 14.2.1", "iOS 14.2.1"),
    ],
)
def test_string_representation(raw_runtime_name, expected_pretty_name):
    assert str(Runtime(raw_runtime_name)) == expected_pretty_name


@pytest.mark.parametrize(
    "first, second, expected_result",
    [
        (
            Runtime("com.apple.CoreSimulator.SimRuntime.tvOS-14-0-2"),
            Runtime("com.apple.CoreSimulator.SimRuntime.tvOS-14-0-2"),
            True,
        ),
        (
            "com.apple.CoreSimulator.SimRuntime.tvOS-14-0-2",
            Runtime("com.apple.CoreSimulator.SimRuntime.tvOS-14-0-2"),
            True,
        ),
        (Runtime("tvOS-14-0-2"), Runtime("com.apple.CoreSimulator.SimRuntime.tvOS-14-0-2"), True),
        (Runtime("tvOS-14-0-2"), Runtime("tvOS 14.0.2"), True),
        (Runtime("tvOS-14-0-2"), "tvOS 14.0.2", True),
        (Runtime("xrOS-1-0"), "visionOS 1.0", True),
        ("tvOS 14.0.2", Runtime("tvOS-14-0-2"), True),
        (Runtime("iOS 13.1"), Runtime("iOS-13-1"), True),
        (Runtime("tvOS-14-0-2"), "tvOS 14.0", False),
        ("tvOS 14.0.2", Runtime("tvOS-14-0"), False),
        (Runtime("iOS 13.1"), Runtime("iOS-13-2"), False),
        (Runtime("iOS 13.2"), Runtime("iOS 13.1"), False),
    ],
)
def test_equality(first, second, expected_result):
    comparison_result = first == second
    assert comparison_result is expected_result


@pytest.mark.parametrize(
    "compare_to",
    [
        1,
        1.0,
        1j,
        object(),
        [],
        tuple(),
        set(),
        dict(),
    ],
)
def test_equality_to_invalid_type(compare_to):
    with pytest.raises(ValueError) as exception_info:
        _ = Runtime("iOS 1") == compare_to
    error = exception_info.value
    assert str(error) == f"Cannot compare {Runtime.__name__} with {compare_to.__class__.__name__}"


def test_total_ordering():
    expected_ordering = [
        "iOS 1.0.0",
        "iOS 1.0.1",
        "iOS 2.9.4",
        "iOS 2.10",
        "tvOS 4.1",
        "tvOS 7.2.1",
        "tvOS 7.2.2",
        "visionOS 1.0",
        "visionOS 1.1",
        "watchOS 6.1",
        "watchOS 6.1.0",
        "watchOS 6.1.1",
        "watchOS 7.2",
    ]
    ordered = sorted(
        [
            "iOS 1.0.0",
            "watchOS 6.1.1",
            "visionOS 1.0",
            "iOS 2.9.4",
            "tvOS 7.2.2",
            "visionOS 1.1",
            "iOS 1.0.1",
            "watchOS 6.1",
            "watchOS 6.1.0",
            "tvOS 7.2.1",
            "tvOS 4.1",
            "watchOS 7.2",
            "iOS 2.10",
        ],
        key=Runtime,
    )
    assert ordered == expected_ordering


def test_sort_runtimes_with_device_specific_runtime():
    runtimes = [
        Runtime("com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4"),
        Runtime("com.apple.CoreSimulator.SimRuntime.iOS-27-2"),
        Runtime("com.apple.CoreSimulator.SimRuntime.iOS-27-0"),
    ]
    ordered = sorted(runtimes)
    assert [str(runtime) for runtime in ordered] == ["iOS 27.0", "iOS 27.2", "iOS 27.2"]


@pytest.mark.parametrize(
    "raw_runtime_name",
    [
        "iOS 14.2.1",
        "tvOS 14",
        "watchOS 7",
        "visionOS 1.0",
        "xrOS-1-0",
        " iOS 14.2.1",
        "com.apple.CoreSimulator.SimRuntime.iOS-14-0",
        "com.apple.CoreSimulator.SimRuntime.tvOS-14-0-2",
        "com.apple.CoreSimulator.SimRuntime.xrOS-1-0",
        "com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4",
        "iPhone 15 iOS 14.2.1",
    ],
)
def test_validate_valid_runtime(raw_runtime_name):
    Runtime(raw_runtime_name).validate()


@pytest.mark.parametrize(
    "raw_runtime_name, expected_error",
    [
        ("iOS", "Invalid runtime 'iOS', missing runtime version"),
        (
            "com.apple.CoreSimulator.SimRuntime.iOS",
            "Invalid runtime 'com.apple.CoreSimulator.SimRuntime.iOS', missing runtime version",
        ),
        ("iPhone 15 iOS", "Invalid runtime 'iPhone 15 iOS', missing runtime version"),
        ("com.example.v2.iOS", "Invalid runtime 'com.example.v2.iOS', missing runtime version"),
        ("14.2.1", "Invalid runtime '14.2.1', missing runtime name"),
        (
            "com.apple.CoreSimulator.SimRuntime.14-0",
            "Invalid runtime 'com.apple.CoreSimulator.SimRuntime.14-0', missing runtime name",
        ),
        ("", "Invalid runtime ''"),
        ("not-a-valid-runtime", "Invalid runtime 'not-a-valid-runtime'"),
    ],
)
def test_validate_invalid_runtime(raw_runtime_name, expected_error):
    with pytest.raises(ValueError) as exception_info:
        Runtime(raw_runtime_name).validate()
    assert str(exception_info.value) == expected_error
