# Propolis Mass Spectrometry Search Tool

A local research tool for identifying proteins and small-molecule compounds in bee propolis from mass numbers, peptide peak lists (PMF), or spectrum files.

## Requirements

- Python 3.11 or newer
- Internet connection (for UniProt and optional GNPS queries)

## Quick start

```bash
pip install -r requirements.txt
python run.py
```

Your browser opens automatically at `http://127.0.0.1:5000`.

Press `Ctrl+C` in the terminal to stop the server.

## What it does

| Input | Method |
|---|---|
| Single protein mass | UniProt mass-range search (low confidence — many possible matches) |
| Multiple peptide masses (PMF) | In-silico tryptic digest scoring (same approach as Mascot in PXD039653) |
| Spectrum file (.mgf, .mzML, .mzXML, .txt, .csv) | Parse peaks + b/y fragment scoring |
| Small molecules (< 2000 Da) | Local propolis metabolite list + GNPS |

Results flagged **Confirmed in propolis** match proteins from Shahali et al. 2024 (PXD039653).

## Unsupported formats

`.t2d`, `.raw`, and `.wiff` files are not supported directly. Convert them to mzML or MGF using [ProteoWizard msconvert](https://proteowizard.sourceforge.io).

## Copying to another PC

Copy the entire `cerumen` folder, then run:

```bash
pip install -r requirements.txt
python run.py
```

## Running tests

```bash
pip install pytest
pytest tests/ -v
```

## Data sources

- [UniProt](https://www.uniprot.org/) — protein identification
- [PXD039653](https://proteomecentral.proteomexchange.org/cgi/GetDataset?ID=PXD039653) — propolis reference protein list
- [GNPS](https://gnps.ucsd.edu/) — natural product compound lookup
- Bundled propolis metabolite mass list (phenolic acids, flavonoids)

## Reference

Shahali et al. (2024). *Proteome analysis of propolis deciphering the origin and function of its proteins.* Journal of Food Composition and Analysis, 126, 105869.
