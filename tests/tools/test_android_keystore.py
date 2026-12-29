import argparse

import pytest

from codemagic.models import CertificateAttributes
from codemagic.tools import AndroidKeystore
from codemagic.tools.android_keystore.arguments import AndroidKeystoreIssuerArgument


@pytest.mark.parametrize(
    "issuer_organization, expected_organization",
    [
        ("Acme, Inc.", "Acme, Inc."),
        ('"Acme, Inc."', "Acme, Inc."),
        (r"Acme\, Inc.", "Acme, Inc."),
    ],
)
def test_get_certificate_attributes_individual_options(issuer_organization, expected_organization):
    attributes = AndroidKeystore._get_certificate_attributes(
        issuer_common_name=None,
        issuer_organization=issuer_organization,
        issuer_organization_unit=None,
        issuer_locality=None,
        issuer_state_or_province=None,
        issuer_country="US",
        issuer_distinguished_name=None,
    )
    assert attributes == CertificateAttributes(organization=expected_organization, country="US")
    assert attributes.get_distinguished_name() == r"O=Acme\, Inc.,C=US"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"issuer_organization": r"\00abc", "issuer_distinguished_name": None},
        {"issuer_organization": None, "issuer_distinguished_name": r"O=\00abc"},
    ],
)
def test_get_certificate_attributes_rejects_nul(cli_argument_group, kwargs):
    AndroidKeystoreIssuerArgument.ORGANIZATION.register(cli_argument_group)
    AndroidKeystoreIssuerArgument.DISTINGUISHED_NAME.register(cli_argument_group)
    with pytest.raises(argparse.ArgumentError):
        AndroidKeystore._get_certificate_attributes(
            issuer_common_name=None,
            issuer_organization_unit=None,
            issuer_locality=None,
            issuer_state_or_province=None,
            issuer_country=None,
            **kwargs,
        )
