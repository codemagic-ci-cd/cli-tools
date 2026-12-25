from __future__ import annotations

import re
from dataclasses import dataclass
from dataclasses import field
from dataclasses import fields
from typing import Iterable
from typing import Iterator
from typing import Optional
from typing import Tuple

# String representation of distinguished names is defined in RFC 4514. Quoted values
# are from the older RFC 1779, but "keytool" and other tools still support them.
_ESCAPE_SEQUENCE = r'\\(?:[ "#+,;<=>\\]|[0-9a-fA-F]{2})'
_COMPONENT_PATTERN = re.compile(
    rf"""
    \s*
    (?:
        (?P<name>[^=,]*)=\s*
        (?:
            "(?P<quoted_value>(?:{_ESCAPE_SEQUENCE}|[^"\\])*)"
            |
            (?P<value>(?!\#)(?:{_ESCAPE_SEQUENCE}|[^"+,;<>\\])*?)
        )
    )?
    \s*(?:,|\Z)
    """,
    re.VERBOSE,
)


@dataclass
class CertificateAttributes:
    common_name: Optional[str] = field(default=None, metadata={"abbr": "CN"})
    organizational_unit: Optional[str] = field(default=None, metadata={"abbr": "OU"})
    organization: Optional[str] = field(default=None, metadata={"abbr": "O"})
    locality: Optional[str] = field(default=None, metadata={"abbr": "L"})
    state_or_province: Optional[str] = field(default=None, metadata={"abbr": "S"})
    country: Optional[str] = field(default=None, metadata={"abbr": "C"})

    @classmethod
    def from_distinguished_name(cls, distinguished_name: str) -> CertificateAttributes:
        """
        Convert distinguished name like
        "CN=Sample Cert, OU=R&D, O=Company Ltd., L=Dublin 4, S=Dublin, C=IE"
        name to CertificateAttributes. Special characters in the values have to be either
        escaped with a backslash or enclosed in quotes: "O=Acme\\, Inc." or 'O="Acme, Inc."'
        """
        certificate_attributes = cls()
        for short_name, value in cls._iter_distinguished_name_components(distinguished_name):
            for class_field in fields(cls):
                if class_field.metadata["abbr"] == short_name:
                    setattr(certificate_attributes, class_field.name, value)
                    break
            else:
                raise ValueError(f"Unknown attribute name {short_name!r} in certificate distinguished name")
        return certificate_attributes

    @classmethod
    def _iter_distinguished_name_components(cls, distinguished_name: str) -> Iterator[Tuple[str, str]]:
        position = 0
        while position < len(distinguished_name):
            match = _COMPONENT_PATTERN.match(distinguished_name, position)
            if match is None:
                raise ValueError(f"Invalid certificate distinguished name {distinguished_name!r}")
            position = match.end()
            if match["name"] is None:
                continue  # Ignore empty components
            value = match["value"] if match["quoted_value"] is None else match["quoted_value"]
            yield match["name"], cls._unescape_value(value)

    @classmethod
    def _escape_value(cls, value: str) -> str:
        return re.sub(r'(["#+,;<>\\])', r"\\\1", value)

    @classmethod
    def _unescape_value(cls, value: str) -> str:
        def unescape(match: re.Match) -> str:
            if match["hex_pairs"]:
                return bytes.fromhex(match["hex_pairs"].replace("\\", "")).decode()
            return match["character"]

        return re.sub(r"(?P<hex_pairs>(?:\\[0-9a-fA-F]{2})+)|\\(?P<character>.)", unescape, value)

    def is_valid(self) -> bool:
        """
        Verify that at least one attribute is specified
        """
        return bool(self.get_components())

    def get_components(self) -> Iterable[Tuple[str, str]]:
        """
        Returns the components of this name, as a sequence of 2-tuples.
        """
        components_table = tuple(
            (instance_field.metadata["abbr"], getattr(self, instance_field.name)) for instance_field in fields(self)
        )
        return [(name, value) for name, value in components_table if value is not None]

    def get_distinguished_name(self) -> str:
        components = self.get_components()
        if not components:
            raise ValueError("At least one certificate attribute is required to be non-empty")
        return ",".join(f"{name}={self._escape_value(value)}" for name, value in components)
