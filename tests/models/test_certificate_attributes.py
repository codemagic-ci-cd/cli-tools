import pytest

from codemagic.models import CertificateAttributes


@pytest.mark.parametrize(
    "certificate_attributes, expected_components",
    [
        (CertificateAttributes(), []),
        (CertificateAttributes(common_name="Common name"), [("CN", "Common name")]),
        (CertificateAttributes(common_name="C N", locality="Locality"), [("CN", "C N"), ("L", "Locality")]),
        (CertificateAttributes(country="Country", locality="Locality"), [("L", "Locality"), ("C", "Country")]),
    ],
)
def test_get_components(certificate_attributes, expected_components):
    assert certificate_attributes.get_components() == expected_components


@pytest.mark.parametrize(
    "distinguished_name, expected_certificate_attributes",
    [
        (
            "CN=Sample Cert, OU=R&D, O=Company Ltd., L=Dublin 4, S=Dublin, C=IE",
            CertificateAttributes(
                common_name="Sample Cert",
                organizational_unit="R&D",
                organization="Company Ltd.",
                locality="Dublin 4",
                state_or_province="Dublin",
                country="IE",
            ),
        ),
        ("S=Dublin, C=IE", CertificateAttributes(state_or_province="Dublin", country="IE")),
        ("S=Dublin,C=IE", CertificateAttributes(state_or_province="Dublin", country="IE")),
        ("CN=Sample Cert, C=EE", CertificateAttributes(common_name="Sample Cert", country="EE")),
        ("CN=Sample Cert,C=EE", CertificateAttributes(common_name="Sample Cert", country="EE")),
        (
            "CN=Sample Cert, O=Company,C=EE",
            CertificateAttributes(common_name="Sample Cert", organization="Company", country="EE"),
        ),
    ],
)
def test_from_distinguished_name(distinguished_name, expected_certificate_attributes):
    certificate_attributes = CertificateAttributes.from_distinguished_name(distinguished_name)
    assert certificate_attributes == expected_certificate_attributes
    assert certificate_attributes.is_valid() is True


@pytest.mark.parametrize(
    "distinguished_name, expected_organization",
    [
        (r"O=Acme\, Inc.,C=US", "Acme, Inc."),
        ('O="Acme, Inc.",C=US', "Acme, Inc."),
        ('O= "Acme, Inc." , C=US', "Acme, Inc."),
        ('O=" Acme ",C=US', "Acme"),
        (r'O="Acme \"A, B\" Inc.", C=US', 'Acme "A, B" Inc.'),
        (r"O=A\+B \<C\>\; \"D\",C=US", 'A+B <C>; "D"'),
        (r"O=A \\ B,C=US", r"A \ B"),
        (r"O=\#1 Company,C=US", "#1 Company"),
        ("O=A=B,C=US", "A=B"),
        (r"O=A\=B,C=US", "A=B"),
        (r"O=Caf\C3\A9,C=US", "Café"),
        (r"O=Acme\ ,C=US", "Acme "),
        (r"O=\ Acme\ ,C=US", " Acme "),
        (r"O=\20Acme\20,C=US", " Acme "),
        ("O=,C=US", ""),
        (",O=Acme, ,C=US,", "Acme"),
    ],
)
def test_from_distinguished_name_special_characters(distinguished_name, expected_organization):
    certificate_attributes = CertificateAttributes.from_distinguished_name(distinguished_name)
    assert certificate_attributes == CertificateAttributes(organization=expected_organization, country="US")


@pytest.mark.parametrize(
    "distinguished_name",
    [
        "Acme",
        "O=Acme, Inc.,C=US",
        'O="Acme, Inc.,C=US',
        'O="Acme" Inc.,C=US',
        "OU=Engineering+O=Acme,C=US",
        "O=Acme;C=US",
        "O=#0C0141,C=US",
        r"O=Acme\z,C=US",
        r"O=Acme\C3,C=US",
        r"O=\00abc,C=US",
        "O=Acme\x00,C=US",
        "O=Acme\\",
        "X=Acme,C=US",
    ],
)
def test_from_invalid_distinguished_name(distinguished_name):
    with pytest.raises(ValueError):
        CertificateAttributes.from_distinguished_name(distinguished_name)


def test_from_empty_distinguished_name():
    certificate_attributes = CertificateAttributes.from_distinguished_name("")
    assert certificate_attributes.get_components() == []
    assert certificate_attributes.is_valid() is False


@pytest.mark.parametrize(
    "certificate_attributes, expected_distinguished_name",
    [
        (
            CertificateAttributes(
                common_name="Sample Cert",
                organizational_unit="R&D",
                organization="Company Ltd.",
                locality="Dublin 4",
                state_or_province="Dublin",
                country="IE",
            ),
            "CN=Sample Cert,OU=R&D,O=Company Ltd.,L=Dublin 4,S=Dublin,C=IE",
        ),
        (CertificateAttributes(state_or_province="Dublin", country="IE"), "S=Dublin,C=IE"),
        (CertificateAttributes(common_name="Sample Cert", country="EE"), "CN=Sample Cert,C=EE"),
        (
            CertificateAttributes(common_name="Sample Cert", organization="Company", country="EE"),
            "CN=Sample Cert,O=Company,C=EE",
        ),
    ],
)
def test_get_distinguished_name(certificate_attributes, expected_distinguished_name):
    distinguished_name = certificate_attributes.get_distinguished_name()
    assert distinguished_name == expected_distinguished_name


@pytest.mark.parametrize(
    "organization, expected_distinguished_name",
    [
        ("Acme, Inc.", r"O=Acme\, Inc.,C=US"),
        ('A+B <C>; "D"', r"O=A\+B \<C\>\; \"D\",C=US"),
        (r"A \ B", r"O=A \\ B,C=US"),
        ("#1 Company", r"O=\#1 Company,C=US"),
        ("A=B", "O=A=B,C=US"),
        ("Café", "O=Café,C=US"),
        (" Acme ", r"O=\ Acme\ ,C=US"),
        (" ", r"O=\ ,C=US"),
        ("  ", r"O=\ \ ,C=US"),
        (r"Acme\ ", r"O=Acme\\\ ,C=US"),
        ("", "O=,C=US"),
    ],
)
def test_get_distinguished_name_special_characters(organization, expected_distinguished_name):
    certificate_attributes = CertificateAttributes(organization=organization, country="US")
    distinguished_name = certificate_attributes.get_distinguished_name()
    assert distinguished_name == expected_distinguished_name
    assert CertificateAttributes.from_distinguished_name(distinguished_name) == certificate_attributes


@pytest.mark.parametrize(
    "raw_value, expected_value",
    [
        ("Acme, Inc.", "Acme, Inc."),
        ('"Acme, Inc."', "Acme, Inc."),
        (r"Acme\, Inc.", "Acme, Inc."),
        (r'"Acme \"A, B\" Inc."', 'Acme "A, B" Inc.'),
        (r'"Acme" Inc.', '"Acme" Inc.'),
        ('"Acme, Inc.', '"Acme, Inc.'),
        (r"C:\Users\Acme", r"C:\Users\Acme"),
        (r"Caf\C3\A9", "Café"),
        (r"Acme\C3", r"Acme\C3"),
        (r"\ Acme\ ", " Acme "),
        (r"Acme\ ", "Acme "),
        (r"\20Acme\20", " Acme "),
        ("Acme ", "Acme"),
        (" Acme ", "Acme"),
        ('" Acme "', "Acme"),
        ('"Acme, Inc." ', "Acme, Inc."),
        (' "Acme, Inc." ', "Acme, Inc."),
        ("  ", ""),
        ("", ""),
    ],
)
def test_parse_attribute_value(raw_value, expected_value):
    assert CertificateAttributes.parse_attribute_value(raw_value) == expected_value


@pytest.mark.parametrize("raw_value", [r"\00abc", r'"\00abc"', "abc\x00"])
def test_parse_attribute_value_rejects_nul(raw_value):
    with pytest.raises(ValueError):
        CertificateAttributes.parse_attribute_value(raw_value)
