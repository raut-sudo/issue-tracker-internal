"""
Tests for name generation utilities (Teams-style unique name assignment).
"""

from app.utils.name import format_display_name, generate_candidate, normalize_name


class TestFormatDisplayName:
    def test_title_cases_words(self):
        assert format_display_name("john doe") == "John Doe"

    def test_strips_extra_whitespace(self):
        assert format_display_name("  john   doe  ") == "John Doe"

    def test_already_formatted(self):
        assert format_display_name("John Doe") == "John Doe"

    def test_single_word(self):
        assert format_display_name("alice") == "Alice"

    def test_all_caps(self):
        assert format_display_name("JOHN DOE") == "John Doe"


class TestNormalizeName:
    def test_lowercases(self):
        assert normalize_name("John Doe") == "john doe"

    def test_collapses_whitespace(self):
        assert normalize_name("John   Doe") == "john doe"


class TestGenerateCandidate:
    def test_first_user_gets_no_suffix(self):
        assert generate_candidate("John Doe", []) == "John Doe"

    def test_second_user_gets_suffix_1(self):
        assert generate_candidate("John Doe", ["John Doe"]) == "John Doe 1"

    def test_third_user_gets_suffix_2(self):
        assert generate_candidate("John Doe", ["John Doe", "John Doe 1"]) == "John Doe 2"

    def test_gap_fills_next_after_max(self):
        """If 'John Doe 1' is missing, next after 'John Doe 3' is still 4."""
        assert generate_candidate("John Doe", ["John Doe", "John Doe 3"]) == "John Doe 4"

    def test_case_insensitive_matching(self):
        assert generate_candidate("John Doe", ["john doe"]) == "John Doe 1"

    def test_does_not_match_different_prefix(self):
        assert generate_candidate("John Doe", ["John Doering"]) == "John Doe"
