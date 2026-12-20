from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from unittest.mock import patch

import pytest

from olmocr.prompts.prompts import PageResponse
from olmocr.train.front_matter import FrontMatterParser


@dataclass(frozen=True)
class Pep604FrontMatter:
    primary_language: str | None
    is_valid: bool


class TestFrontMatterParserEdgeCases:
    def test_valid_front_matter_lf_and_eof_closing(self):
        parser = FrontMatterParser(front_matter_class=PageResponse)
        markdown = "---\nprimary_language: en\nis_rotation_valid: true\nrotation_correction: 0\nis_table: false\nis_diagram: false\n---\nDocument body.\n"
        front_matter, text = parser._extract_front_matter_and_text(markdown)
        page = parser._parse_front_matter(front_matter, text)
        assert page.primary_language == "en"
        assert page.natural_text == "Document body."

        markdown_eof = "---\nprimary_language: en\nis_rotation_valid: true\nrotation_correction: 0\nis_table: false\nis_diagram: false\n---"
        front_matter_eof, text_eof = parser._extract_front_matter_and_text(markdown_eof)
        page_eof = parser._parse_front_matter(front_matter_eof, text_eof)
        assert page_eof.primary_language == "en"
        assert page_eof.natural_text is None

    @pytest.mark.parametrize(
        "markdown",
        [
            "---\njust a plain scalar\n---\nBody text",
            "---\n- item1\n- item2\n---\nBody text",
            "---\n123\n---\nBody text",
        ],
    )
    def test_non_mapping_yaml_falls_back_to_empty_dict(self, markdown):
        parser = FrontMatterParser(front_matter_class=None)
        front_matter, text = parser._extract_front_matter_and_text(markdown)
        assert front_matter == {}
        assert text == markdown.strip()

        parser_with_class = FrontMatterParser(front_matter_class=PageResponse)
        with pytest.raises(ValueError, match="Missing required field"):
            parser_with_class._parse_front_matter(front_matter, text)

    def test_crlf_front_matter_delimiters(self):
        parser = FrontMatterParser(front_matter_class=PageResponse)
        markdown = (
            "---\r\n"
            "primary_language: en\r\n"
            "is_rotation_valid: true\r\n"
            "rotation_correction: 0\r\n"
            "is_table: false\r\n"
            "is_diagram: false\r\n"
            "---\r\n"
            "CRLF body text.\r\n"
        )
        front_matter, text = parser._extract_front_matter_and_text(markdown)
        assert front_matter["primary_language"] == "en"
        assert text == "CRLF body text."

        page = parser._parse_front_matter(front_matter, text)
        assert page.primary_language == "en"
        assert page.natural_text == "CRLF body text."

    @pytest.mark.parametrize(
        "markdown,expected_text",
        [
            ("---\n---\nBody after empty front matter", "Body after empty front matter"),
            ("---\r\n---\r\nBody after CRLF empty front matter", "Body after CRLF empty front matter"),
            ("---\n---", ""),
        ],
    )
    def test_empty_front_matter_block(self, markdown, expected_text):
        parser = FrontMatterParser(front_matter_class=None)
        front_matter, text = parser._extract_front_matter_and_text(markdown)
        assert front_matter == {}
        assert text == expected_text

    def test_closing_delimiter_ignores_prefixed_dashes_in_yaml(self):
        parser = FrontMatterParser(front_matter_class=None)
        markdown = '---\nnote: "first line\n---not-a-closing-delimiter\n----\nlast line"\nprimary_language: en\n---\nActual body\n'
        front_matter, text = parser._extract_front_matter_and_text(markdown)
        assert front_matter["primary_language"] == "en"
        assert "---not-a-closing-delimiter" in front_matter["note"]
        assert "----" in front_matter["note"]
        assert text == "Actual body"

    def test_is_optional_str_supports_pep604_union(self):
        parser = FrontMatterParser(front_matter_class=Pep604FrontMatter)
        assert parser._is_optional_str(Optional[str]) is True
        assert parser._is_optional_str(str | None) is True
        assert parser._is_optional_str(None | str) is True
        assert parser._is_optional_str(str | int | None) is False
        assert parser._is_optional_str(str) is False

        # YAML 1.1/custom booleans like False or empty string should normalize to None
        parsed_bool = parser._parse_front_matter({"primary_language": False, "is_valid": True}, "")
        assert parsed_bool.primary_language is None
        parsed_empty = parser._parse_front_matter({"primary_language": "", "is_valid": True}, "")
        assert parsed_empty.primary_language is None

    def test_call_without_markdown_path_raises_value_error_not_key_error(self):
        parser = FrontMatterParser(front_matter_class=PageResponse)
        sample = {"markdown_content": "Plain text without front matter"}
        with pytest.raises(ValueError, match="Error parsing front matter for <in-memory>"):
            parser(sample)

    @patch.object(Path, "read_text")
    def test_call_with_markdown_path_preserves_path_in_error_message(self, mock_read_text):
        mock_read_text.return_value = "Plain text without front matter"
        parser = FrontMatterParser(front_matter_class=PageResponse)
        sample = {"markdown_path": Path("/path/to/file.md")}
        with pytest.raises(ValueError, match=r"Error parsing front matter for /path/to/file\.md"):
            parser(sample)
