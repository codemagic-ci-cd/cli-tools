from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Dict
from typing import List
from unittest import mock

import pytest

from codemagic.models.junit import Error
from codemagic.models.junit import Property
from codemagic.models.junit import Skipped
from codemagic.models.junit import TestCase
from codemagic.models.junit import TestSuites
from codemagic.models.xctests import XcResultTool
from codemagic.models.xctests.converter import XcResultConverter
from codemagic.models.xctests.xcresult import XcTestNode
from codemagic.models.xctests.xcresult import XcTestNodeType
from codemagic.models.xctests.xcresult import XcTestResult


@pytest.fixture
def expected_properties() -> List[Property]:
    return [
        Property(name="device_architecture", value="arm64"),
        Property(name="device_identifier", value="D4A58F38-8890-43BE-93F9-3D268010475D"),
        Property(name="device_name", value="iPhone SE (3rd generation)"),
        Property(name="device_operating_system", value="18.0"),
        Property(name="device_platform", value="iOS Simulator"),
        Property(name="ended_time", value="2024-10-15T00:00:00"),
        Property(name="started_time", value="2024-10-15T00:00:00"),
    ]


@pytest.fixture(autouse=True)
def patch_xcresulttool(test_results_summary_dict, test_results_tests_dict):
    mock_tests = mock.patch.object(XcResultTool, "get_test_report_tests", lambda _: test_results_tests_dict)
    mock_summary = mock.patch.object(XcResultTool, "get_test_report_summary", lambda _: test_results_summary_dict)
    with mock_tests, mock_summary:
        yield


@mock.patch("codemagic.models.xctests.converter.datetime")
def test_converter(mock_datetime, expected_properties):
    mock_datetime.fromtimestamp.return_value = datetime(2024, 10, 15, tzinfo=timezone.utc)

    test_suites: TestSuites = XcResultConverter(...).convert()

    assert test_suites.name == "Test - banaan"
    assert test_suites.disabled == 0
    assert test_suites.errors == 3
    assert test_suites.failures is None
    assert test_suites.skipped == 1
    assert test_suites.tests == 8
    assert test_suites.time == 5.46875
    assert len(test_suites.test_suites) == 2

    ts = test_suites.test_suites[0]  # Unit tests testsuite assertions
    assert ts.disabled == 0
    assert ts.errors == 2
    assert ts.failures is None
    assert ts.name == "banaanTests [iOS 18.0 iPhone SE (3rd generation)]"
    assert ts.package == "banaanTests"
    assert ts.skipped == 1
    assert ts.tests == 6
    assert ts.time == 0.46875
    assert ts.timestamp == "2024-10-15T00:00:00"
    assert ts.properties == [*expected_properties, Property(name="title", value="banaanTests")]
    assert len(ts.testcases) == 6
    assert ts.testcases[0] == TestCase(
        classname="banaanTests",
        name="testDisabledExample()",
        status="Passed",
        time=0.0011,
    )
    assert ts.testcases[1] == TestCase(
        classname="banaanTests",
        name="testExample()",
        status="Passed",
        time=0.00045,
    )
    assert ts.testcases[2] == TestCase(
        classname="banaanTests",
        name="testExceptionExample()",
        status="Failed",
        time=0.2,
        error=Error(message='banaanTests.swift:50: failed: caught error: "badInput"', type="Error"),
    )
    assert ts.testcases[3] == TestCase(
        classname="banaanTests",
        name="testFailExample()",
        status="Failed",
        time=0.002,
        error=Error(message="banaanTests.swift:44: failed - This won't make the cut", type="Failure"),
    )
    assert ts.testcases[4] == TestCase(
        classname="banaanTests",
        name="testPerformanceExample()",
        status="Passed",
        time=0.26,
    )
    assert ts.testcases[5] == TestCase(
        classname="banaanTests",
        name="testSkippedExample()",
        status="Skipped",
        time=0.0052,
        skipped=Skipped(message="Test skipped - This test is skipped"),
    )

    ts = test_suites.test_suites[1]  # UI tests testsuite assertions
    assert ts.disabled == 0
    assert ts.errors == 1
    assert ts.failures is None
    assert ts.name == "banaanUITests [iOS 18.0 iPhone SE (3rd generation)]"
    assert ts.package == "banaanUITests"
    assert ts.skipped == 0
    assert ts.tests == 2
    assert ts.time == 5.0
    assert ts.timestamp == "2024-10-15T00:00:00"
    assert ts.properties == [*expected_properties, Property(name="title", value="banaanUITests")]

    assert len(ts.testcases) == 2
    assert ts.testcases[0] == TestCase(
        classname="banaanUITests",
        name="testUIExample()",
        status="Passed",
        time=2.0,
    )
    assert ts.testcases[1] == TestCase(
        classname="banaanUITests",
        name="testUIFailExample()",
        status="Failed",
        time=3.0,
        error=Error(message="banaanUITests.swift:40: failed - Bad UI", type="Failure"),
    )


@pytest.fixture
def tests_outside_suites() -> List[Dict[str, Any]]:
    """
    Swift Testing `@Test` functions that are not declared in a suite
    """
    return [
        {
            "duration": "0,25s",
            "name": "freeFunctionPasses()",
            "nodeIdentifier": "freeFunctionPasses()",
            "nodeType": "Test Case",
            "result": "Passed",
        },
        {
            "children": [
                {
                    "name": "FreeTests.swift:8: Expectation failed: 1 == 2",
                    "nodeType": "Failure Message",
                    "result": "Failed",
                },
            ],
            "duration": "0,5s",
            "name": "Custom display name",
            "nodeIdentifier": "freeFunctionFails()",
            "nodeType": "Test Case",
            "result": "Failed",
        },
        {
            "children": [
                {
                    "name": "Test skipped - Not ready yet",
                    "nodeType": "Skip Message",
                },
            ],
            "name": "freeFunctionSkipped()",
            "nodeIdentifier": "freeFunctionSkipped()",
            "nodeType": "Test Case",
            "result": "Skipped",
        },
    ]


@pytest.mark.parametrize("bundle_index", (0, 1))
def test_tests_outside_suites(bundle_index, test_results_tests_dict, tests_outside_suites):
    suites_without_free_tests = XcResultConverter(...).convert().test_suites

    test_bundle = test_results_tests_dict["testNodes"][0]["children"][bundle_index]
    test_bundle["children"].extend(tests_outside_suites)
    test_suites = XcResultConverter(...).convert()

    assert test_suites.tests == 11
    assert test_suites.errors == 4
    assert test_suites.skipped == 2
    assert test_suites.time == 6.21875

    # Tests that belong to a suite are reported as before and are not repeated in the bundle's test suite
    bundle_test_suite = test_suites.test_suites.pop(bundle_index)
    assert test_suites.test_suites == suites_without_free_tests

    bundle_name = test_bundle["name"]
    assert bundle_test_suite.name == f"{bundle_name} [iOS 18.0 iPhone SE (3rd generation)]"
    assert bundle_test_suite.package == bundle_name
    assert bundle_test_suite.tests == 3
    assert bundle_test_suite.errors == 1
    assert bundle_test_suite.skipped == 1
    assert bundle_test_suite.time == 0.75
    assert Property(name="title", value=bundle_name) in bundle_test_suite.properties
    assert bundle_test_suite.testcases == [
        TestCase(
            classname=bundle_name,
            name="freeFunctionPasses()",
            status="Passed",
            time=0.25,
        ),
        TestCase(
            classname=bundle_name,
            name="Custom display name",
            status="Failed",
            time=0.5,
            error=Error(message="FreeTests.swift:8: Expectation failed: 1 == 2", type="Failure"),
        ),
        TestCase(
            classname=bundle_name,
            name="freeFunctionSkipped()",
            status="Skipped",
            time=0.0,
            skipped=Skipped(message="Test skipped - Not ready yet"),
        ),
    ]


def _get_passed_test_case_node(node_identifier: str) -> Dict[str, Any]:
    return {
        "name": node_identifier.split("/")[-1],
        "nodeIdentifier": node_identifier,
        "nodeType": "Test Case",
        "result": "Passed",
    }


def _get_test_suite_node(name: str, *children: Dict[str, Any]) -> Dict[str, Any]:
    return {"children": list(children), "name": name, "nodeType": "Test Suite", "result": "Passed"}


@pytest.mark.parametrize(
    ("test_suite_node", "expected_testcases"),
    (
        pytest.param(
            _get_test_suite_node("banaanTests", _get_passed_test_case_node("banaanTests/testInSuite()")),
            [("banaanTests", "testInSuite()")],
            id="suite with the same name as the bundle",
        ),
        pytest.param(
            _get_test_suite_node(
                "OuterSuite",
                _get_passed_test_case_node("OuterSuite/testInOuterSuite()"),
                _get_test_suite_node(
                    "NestedSuite",
                    _get_passed_test_case_node("OuterSuite/NestedSuite/testInNestedSuite()"),
                ),
            ),
            [("OuterSuite", "testInOuterSuite()"), ("OuterSuite", "testInNestedSuite()")],
            id="nested suite",
        ),
    ),
)
def test_tests_outside_suites_next_to_suite(
    test_suite_node,
    expected_testcases,
    test_results_tests_dict,
    tests_outside_suites,
):
    test_plan = test_results_tests_dict["testNodes"][0]
    test_plan["children"] = [{**test_plan["children"][0], "children": [test_suite_node, *tests_outside_suites]}]

    bundle_test_suite, test_suite = XcResultConverter(...).convert().test_suites

    assert bundle_test_suite.package == "banaanTests"
    assert [(tc.classname, tc.name) for tc in bundle_test_suite.testcases] == [
        ("banaanTests", "freeFunctionPasses()"),
        ("banaanTests", "Custom display name"),
        ("banaanTests", "freeFunctionSkipped()"),
    ]
    assert test_suite.package == test_suite_node["name"]
    assert [(tc.classname, tc.name) for tc in test_suite.testcases] == expected_testcases


def test_bundle_with_only_tests_outside_suites(test_results_tests_dict, tests_outside_suites):
    test_plan = test_results_tests_dict["testNodes"][0]
    test_plan["children"] = [{**test_plan["children"][0], "children": tests_outside_suites}]

    test_suites = XcResultConverter(...).convert()

    assert len(test_suites.test_suites) == 1
    assert test_suites.tests == 3
    assert test_suites.errors == 1
    assert test_suites.skipped == 1
    assert test_suites.has_failed_tests()


@pytest.mark.parametrize(
    ("duration", "expected_value"),
    (
        ("0,00045s", 0.00045),
        ("0,002s", 0.002),
        ("0,0052s", 0.0052),
        ("0,26s", 0.26),
        ("0,2s", 0.2),
        ("2s", 2.0),
        ("3s", 3.0),
        ("1m 3,01s", 63.01),
        ("1m 3.01s", 63.01),
        ("1m 4s", 64.0),
        ("2m 26s", 146.0),
        ("5m 3s", 303.0),
        ("6m", 360.0),
    ),
)
def test_parse_xcresult_test_node_duration_value(duration, expected_value):
    value = XcResultConverter.parse_xcresult_test_node_duration_value(duration)
    assert value == pytest.approx(expected_value)


def test_get_test_case_skipped_from_skip_message_node():
    xc_test_case = XcTestNode(
        name="testSkip()",
        node_type=XcTestNodeType.TEST_CASE,
        result=XcTestResult.SKIPPED,
        children=[
            XcTestNode(
                name="Test skipped - skipping on purpose",
                node_type=XcTestNodeType.SKIP_MESSAGE,
            ),
        ],
    )
    assert XcResultConverter._get_test_case_skipped(xc_test_case) == Skipped(
        message="Test skipped - skipping on purpose",
    )


def test_get_test_case_skipped_deduplicates_identical_messages():
    message = "Test skipped - skipping on purpose"
    xc_test_case = XcTestNode(
        name="testSkip()",
        node_type=XcTestNodeType.TEST_CASE,
        result=XcTestResult.SKIPPED,
        children=[
            XcTestNode(
                name=message,
                node_type=XcTestNodeType.FAILURE_MESSAGE,
                result=XcTestResult.SKIPPED,
            ),
            XcTestNode(
                name=message,
                node_type=XcTestNodeType.SKIP_MESSAGE,
            ),
        ],
    )
    assert XcResultConverter._get_test_case_skipped(xc_test_case) == Skipped(message=message)


def test_get_test_case_error_excludes_expected_failures():
    real_failure = 'XCTAssertEqual failed: ("3") is not equal to ("4") - should be real failure'
    xc_test_case = XcTestNode(
        name="testExpectedFailureThenRealFailure()",
        node_type=XcTestNodeType.TEST_CASE,
        result=XcTestResult.FAILED,
        children=[
            XcTestNode(
                name=real_failure,
                node_type=XcTestNodeType.FAILURE_MESSAGE,
            ),
            XcTestNode(
                name="known bad assertion",
                node_type=XcTestNodeType.EXPECTED_FAILURE,
                children=[
                    XcTestNode(
                        name="nested expected failure message",
                        node_type=XcTestNodeType.FAILURE_MESSAGE,
                    ),
                ],
            ),
            XcTestNode(
                name="expected failure via result",
                node_type=XcTestNodeType.FAILURE_MESSAGE,
                result=XcTestResult.EXPECTED_FAILURE,
            ),
        ],
    )
    assert XcResultConverter._get_test_case_error(xc_test_case) == Error(
        message=real_failure,
        type="Failure",
    )


def test_get_test_case_system_out_from_expected_failure_children():
    xc_test_case = XcTestNode(
        name="testExpectedFailure()",
        node_type=XcTestNodeType.TEST_CASE,
        node_identifier="ExpectedFailureProbeTests/testExpectedFailure()",
        result=XcTestResult.EXPECTED_FAILURE,
        children=[
            XcTestNode(
                name="known bad assertion",
                node_type=XcTestNodeType.EXPECTED_FAILURE,
            ),
        ],
    )
    xc_test_suite = XcTestNode(name="ExpectedFailureProbeTests", node_type=XcTestNodeType.TEST_SUITE)

    test_case = XcResultConverter._get_test_case(xc_test_case, xc_test_suite)

    assert test_case == TestCase(
        name="testExpectedFailure()",
        classname="ExpectedFailureProbeTests",
        error=None,
        time=0.0,
        status="Expected Failure",
        skipped=None,
        system_out="known bad assertion",
    )


def test_get_test_case_system_out_absent_for_success():
    xc_test_case = XcTestNode(
        name="testPass()",
        node_type=XcTestNodeType.TEST_CASE,
        result=XcTestResult.PASSED,
    )
    assert XcResultConverter._get_test_case_system_out(xc_test_case) is None


def test_get_test_case_system_out_on_failed_case_with_expected_failures():
    real_failure = 'XCTAssertEqual failed: ("3") is not equal to ("4") - should be real failure'
    xc_test_case = XcTestNode(
        name="testExpectedFailureThenRealFailure()",
        node_type=XcTestNodeType.TEST_CASE,
        node_identifier="ExpectedFailureProbeTests/testExpectedFailureThenRealFailure()",
        result=XcTestResult.FAILED,
        children=[
            XcTestNode(
                name=real_failure,
                node_type=XcTestNodeType.FAILURE_MESSAGE,
            ),
            XcTestNode(
                name="known bad assertion",
                node_type=XcTestNodeType.EXPECTED_FAILURE,
                children=[
                    XcTestNode(
                        name="nested expected failure message",
                        node_type=XcTestNodeType.FAILURE_MESSAGE,
                    ),
                ],
            ),
            XcTestNode(
                name="expected failure via result",
                node_type=XcTestNodeType.FAILURE_MESSAGE,
                result=XcTestResult.EXPECTED_FAILURE,
            ),
        ],
    )
    xc_test_suite = XcTestNode(name="ExpectedFailureProbeTests", node_type=XcTestNodeType.TEST_SUITE)

    test_case = XcResultConverter._get_test_case(xc_test_case, xc_test_suite)

    assert test_case.error == Error(message=real_failure, type="Failure")
    assert test_case.system_out == "known bad assertion\nexpected failure via result"
    assert test_case.status == "Failed"
    assert test_case.skipped is None
