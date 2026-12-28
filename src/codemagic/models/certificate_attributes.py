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
_TRIM_UNESCAPED_SPACES_PATTERN = re.compile(rf"[ ]*(?P<value>(?:{_ESCAPE_SEQUENCE}|.)*?)[ ]*", re.DOTALL)
_QUOTED_VALUE_PATTERN = re.compile(rf'^"(?P<quoted_value>(?:{_ESCAPE_SEQUENCE}|[^"\\])*)"\Z')
_VALID_ESCAPE_PATTERN = re.compile(r"(?P<hex_pairs>(?:\\[0-9a-fA-F]{2})+)|\\(?P<character>[ \"#+,;<=>\\])")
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
            if match["quoted_value"] is not None:
                yield match["name"], cls._unescape_value(match["quoted_value"]).strip(" ")
            else:
                yield match["name"], cls._unescape_value(match["value"])

    @classmethod
    def parse_attribute_value(cls, value: str) -> str:
        """
        Parse an individual issuer attribute value the same way keytool does:
        unquote a value that is fully wrapped in quotes and unescape valid
        backslash escapes, treating everything else as plain text.
        """
        trimmed_match = _TRIM_UNESCAPED_SPACES_PATTERN.fullmatch(value)
        assert trimmed_match is not None
        value = trimmed_match["value"]

        quoted_match = _QUOTED_VALUE_PATTERN.match(value)
        if quoted_match is not None:
            return cls._unescape_value(quoted_match["quoted_value"]).strip(" ")

        def unescape(match: re.Match) -> str:
            if match["hex_pairs"]:
                try:
                    decoded = bytes.fromhex(match["hex_pairs"].replace("\\", "")).decode()
                except UnicodeDecodeError:
                    return match.group(0)
                if "\x00" in decoded:
                    raise ValueError("Certificate attribute value cannot contain NUL byte")
                return decoded
            return match["character"]

        unescaped = _VALID_ESCAPE_PATTERN.sub(unescape, value)
        if "\x00" in unescaped:
            raise ValueError("Certificate attribute value cannot contain NUL byte")
        return unescaped

    @classmethod
    def _escape_value(cls, value: str) -> str:
        escaped = re.sub(r'(["#+,;<>\\])', r"\\\1", value)
        if value.startswith(" "):
            escaped = f"\\{escaped}"
        if len(value) > 1 and value.endswith(" "):
            escaped = f"{escaped[:-1]}\\ "
        return escaped

    @classmethod
    def _unescape_value(cls, value: str) -> str:
        def unescape(match: re.Match) -> str:
            if match["hex_pairs"]:
                decoded = bytes.fromhex(match["hex_pairs"].replace("\\", "")).decode()
                if "\x00" in decoded:
                    raise ValueError("Certificate attribute value cannot contain NUL byte")
                return decoded
            return match["character"]

        unescaped = re.sub(r"(?P<hex_pairs>(?:\\[0-9a-fA-F]{2})+)|\\(?P<character>.)", unescape, value)
        if "\x00" in unescaped:
            raise ValueError("Certificate attribute value cannot contain NUL byte")
        return unescaped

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
