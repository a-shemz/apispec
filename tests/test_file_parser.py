"""Tests for file parser."""

from pathlib import Path

import pytest

from app.services.file_parser import ParseError, UnsupportedFormatError, parse_spectrum_file


SAMPLE_MGF = Path(__file__).resolve().parent.parent / "sample_data" / "example.mgf"


def test_unsupported_format():
    with pytest.raises(UnsupportedFormatError):
        parse_spectrum_file("test.t2d", b"dummy")


def test_parse_plain_peak_list():
    content = b"1000.5 500\n1100.2 800\n1200.1 300\n"
    data = parse_spectrum_file("peaks.txt", content)
    assert len(data.fragments) == 3
    assert data.parent_mass == 1100.2


def test_parse_mgf_sample():
    if not SAMPLE_MGF.exists():
        pytest.skip("Sample MGF not found")
    data = parse_spectrum_file("example.mgf", SAMPLE_MGF.read_bytes())
    assert data.parent_mass == pytest.approx(14382.3, rel=1e-3)
    assert len(data.fragments) == 7
    assert data.format_detected == "mgf"
