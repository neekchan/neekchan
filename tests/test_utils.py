"""Tests for src/utils.py"""

import pytest
from src.utils import clamp, mask_email, paginate, slugify


class TestSlugify:
    def test_basic(self):
        assert slugify("Hello World") == "hello-world"

    def test_special_chars_stripped(self):
        assert slugify("Hello, World!") == "hello-world"

    def test_multiple_spaces_collapsed(self):
        assert slugify("foo   bar") == "foo-bar"

    def test_leading_trailing_hyphens_removed(self):
        assert slugify("  --hello--  ") == "hello"

    def test_empty_string(self):
        assert slugify("") == ""

    def test_already_slugified(self):
        assert slugify("already-fine") == "already-fine"


class TestPaginate:
    ITEMS = list(range(1, 26))  # [1, 2, ..., 25]

    def test_first_page(self):
        result = paginate(self.ITEMS, page=1, page_size=10)
        assert result["items"] == list(range(1, 11))
        assert result["total"] == 25
        assert result["total_pages"] == 3

    def test_last_page_partial(self):
        result = paginate(self.ITEMS, page=3, page_size=10)
        assert result["items"] == [21, 22, 23, 24, 25]

    def test_page_beyond_range_returns_empty(self):
        result = paginate(self.ITEMS, page=99, page_size=10)
        assert result["items"] == []

    def test_invalid_page_raises(self):
        with pytest.raises(ValueError, match="page must be >= 1"):
            paginate(self.ITEMS, page=0, page_size=10)

    def test_invalid_page_size_raises(self):
        with pytest.raises(ValueError, match="page_size must be >= 1"):
            paginate(self.ITEMS, page=1, page_size=0)

    def test_empty_list(self):
        result = paginate([], page=1, page_size=10)
        assert result["items"] == []
        assert result["total"] == 0
        assert result["total_pages"] == 1


class TestMaskEmail:
    def test_standard_email(self):
        assert mask_email("alice@example.com") == "a***e@example.com"

    def test_short_local_part(self):
        assert mask_email("ab@x.com") == "**@x.com"

    def test_single_char_local(self):
        assert mask_email("a@x.com") == "*@x.com"

    def test_invalid_email_raises(self):
        with pytest.raises(ValueError):
            mask_email("notanemail")


class TestClamp:
    def test_within_range(self):
        assert clamp(5.0, 0.0, 10.0) == 5.0

    def test_below_lo(self):
        assert clamp(-1.0, 0.0, 10.0) == 0.0

    def test_above_hi(self):
        assert clamp(11.0, 0.0, 10.0) == 10.0

    def test_lo_greater_than_hi_raises(self):
        with pytest.raises(ValueError):
            clamp(5.0, 10.0, 0.0)

    def test_boundary_lo(self):
        assert clamp(0.0, 0.0, 10.0) == 0.0

    def test_boundary_hi(self):
        assert clamp(10.0, 0.0, 10.0) == 10.0
