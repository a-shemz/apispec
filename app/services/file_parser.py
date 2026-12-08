"""Spectrum file parsing."""

import csv
import io
import tempfile
from pathlib import Path

from app.models.search_result import Fragment, SpectrumData
from app.utils.constants import CONVERSION_MESSAGE, SUPPORTED_FORMATS, UNSUPPORTED_FORMATS


class UnsupportedFormatError(Exception):
    def __init__(self, ext: str):
        self.ext = ext
        super().__init__(CONVERSION_MESSAGE.format(ext=ext))


class ParseError(Exception):
    pass


def detect_format(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext in UNSUPPORTED_FORMATS:
        raise UnsupportedFormatError(ext)
    if ext not in SUPPORTED_FORMATS:
        raise ParseError(f"Unknown file format '{ext}'. Supported: {', '.join(SUPPORTED_FORMATS)}")
    return ext


def _parse_plain_peak_list(content: str) -> SpectrumData:
    fragments = []
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.replace(",", "\t").split()
        if len(parts) < 1:
            continue
        try:
            mass = float(parts[0])
            intensity = float(parts[1]) if len(parts) > 1 else 100.0
            fragments.append(Fragment(mass=mass, intensity=intensity))
        except ValueError:
            continue
    if not fragments:
        raise ParseError("No peaks found in plain text file.")
    parent = max(fragments, key=lambda f: f.intensity).mass
    return SpectrumData(
        parent_mass=parent,
        fragments=fragments,
        format_detected="txt/csv",
    )


def _parse_mgf(path: str) -> SpectrumData:
    from pyteomics import mgf

    best_spectrum = None
    best_intensity = -1.0
    with mgf.read(path, use_index=False, convert_arrays=0) as reader:
        for spectrum in reader:
            mzs = spectrum.get("m/z array", [])
            intensities = spectrum.get("intensity array", [])
            if len(mzs) == 0:
                continue
            total = float(sum(intensities)) if len(intensities) else 0.0
            params = spectrum.get("params", {})
            pep_mass = spectrum.get("pepmass") or params.get("pepmass")
            if isinstance(pep_mass, (list, tuple)):
                parent = float(pep_mass[0])
            elif pep_mass is not None:
                parent = float(pep_mass)
            else:
                parent = float(max(mzs))
            if total > best_intensity:
                best_intensity = total
                frags = [
                    Fragment(mass=float(m), intensity=float(i))
                    for m, i in zip(mzs, intensities or [100.0] * len(mzs))
                ]
                best_spectrum = SpectrumData(
                    parent_mass=parent,
                    fragments=frags,
                    format_detected="mgf",
                )
    if best_spectrum is None:
        raise ParseError("No spectra found in MGF file.")
    return best_spectrum


def _parse_mzml(path: str) -> SpectrumData:
    from pyteomics import mzml

    best_spectrum = None
    best_intensity = -1.0
    with mzml.read(path) as reader:
        for spectrum in reader:
            if spectrum.get("ms level", 1) != 2:
                continue
            mzs = spectrum.get("m/z array", [])
            intensities = spectrum.get("intensity array", [])
            if len(mzs) == 0:
                continue
            total = float(sum(intensities)) if len(intensities) else 0.0
            precursor = spectrum.get("precursorList", {}).get("precursor", [{}])[0]
            selected = precursor.get("selectedIonList", {}).get("selectedIon", [{}])[0]
            parent = float(selected.get("selected ion m/z", max(mzs)))
            if total > best_intensity:
                best_intensity = total
                frags = [
                    Fragment(mass=float(m), intensity=float(i))
                    for m, i in zip(mzs, intensities)
                ]
                best_spectrum = SpectrumData(
                    parent_mass=parent,
                    fragments=frags,
                    format_detected="mzml",
                )
    if best_spectrum is None:
        raise ParseError("No MS/MS spectra found in mzML file.")
    return best_spectrum


def _parse_mzxml(path: str) -> SpectrumData:
    from pyteomics import mzxml

    best_spectrum = None
    best_intensity = -1.0
    with mzxml.read(path) as reader:
        for spectrum in reader:
            if spectrum.get("msLevel", 1) != 2:
                continue
            mzs = spectrum.get("m/z array", [])
            intensities = spectrum.get("intensity array", [])
            if len(mzs) == 0:
                continue
            total = float(sum(intensities)) if len(intensities) else 0.0
            precursor = spectrum.get("precursorMz", max(mzs))
            if isinstance(precursor, (list, tuple)):
                parent = float(precursor[0])
            else:
                parent = float(precursor)
            if total > best_intensity:
                best_intensity = total
                frags = [
                    Fragment(mass=float(m), intensity=float(i))
                    for m, i in zip(mzs, intensities)
                ]
                best_spectrum = SpectrumData(
                    parent_mass=parent,
                    fragments=frags,
                    format_detected="mzxml",
                )
    if best_spectrum is None:
        raise ParseError("No MS/MS spectra found in mzXML file.")
    return best_spectrum


def parse_spectrum_file(filename: str, file_bytes: bytes) -> SpectrumData:
    ext = detect_format(filename)
    if ext in (".txt", ".csv"):
        text = file_bytes.decode("utf-8", errors="replace")
        data = _parse_plain_peak_list(text)
        data.source_file = filename
        return data

    suffix = ext
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        if ext == ".mgf":
            data = _parse_mgf(tmp_path)
        elif ext == ".mzml":
            data = _parse_mzml(tmp_path)
        elif ext == ".mzxml":
            data = _parse_mzxml(tmp_path)
        else:
            raise ParseError(f"Unsupported format: {ext}")
        data.source_file = filename
        return data
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def parse_peak_list_text(text: str) -> list[Fragment]:
    data = _parse_plain_peak_list(text)
    return data.fragments
