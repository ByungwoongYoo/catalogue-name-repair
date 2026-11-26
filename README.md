# Catalogue name repair

A catalogue editor suspects that a literal substring was dropped from some scientific names. Given an older catalogue and a reference list, this command finds spellings for which exactly one reference name produces the observed string when that substring is removed. If a later catalogue is available, it can check whether the proposed spelling appears under the same record ID there.

## Run the example

Download or clone this repository and open a terminal in its directory. Use Python 3.8 or newer. The program uses the standard library and requires no package installation.

```sh
python literal_recovery.py examples/older.csv examples/reference.txt --later examples/later.csv
python -m unittest -v
```

The first command prints eight record–spelling pairs. Compare them with `examples/expected.csv`. The older form `Abela cali` has a single candidate, `Abelana cali`. The later file contains it for record `one` but not for record `seven`. A different spelling, `Etura solis`, has two possible sources, so the program leaves the candidate field empty. All example data were written for this demonstration.

## Use your own data

The default catalogue is a CSV with columns `record_id` and `spelling`. An ID may occur on multiple rows. Duplicate spellings within the same ID count once. The reference is a UTF-8 text file with one spelling per line. The optional later catalogue must contain exactly the same set of IDs. Both catalogue CSVs default to UTF-8. Use `--encoding` and, if needed, `--later-encoding` for other encodings.

```sh
python literal_recovery.py older.csv reference.txt --token na --output proposals.csv
```

The program deletes every non-overlapping occurrence of the specified token from each reference string, preserving case. A token can occur more than once in a name. An older spelling already present in the reference is left unchanged. For other spellings the output records zero, one or multiple distinct possible sources. Only a single source produces a proposal. With a later catalogue, `in_later_record` records same-ID membership for each proposal. This field is empty when no proposal was made or no later catalogue was supplied. Source files are read-only. The output path, if given, must be new.

For a source with comma-separated scientific names, `--binomials` retains the initial two-part name of each parseable item. It expects one input row per ID and omits items whose initial characters do not match that syntax. This option does not resolve synonyms, authors, infraspecific ranks, or taxonomic identity. An exact inverse can have other causes, and a different reference edition can change the candidates.

## Reproduce the NIKOM example

Use the Korean NIKOM catalogue dated 2 December 2025 and its 3 September 2026 edition, and the WCVP v16 ZIP containing `wcvp_names.csv`. Rename the three downloads locally to match the command below. The 11 August 2026 NIKOM edition used in the earlier public correction is a different file. The earlier comparison page links the archived 2025 data. [Korean public data catalogue](https://www.data.go.kr/data/15109111/fileData.do) · [Archived comparison and original source links](https://woongworks.com/en-nikom-herbal-data-na-correction/) · [WCVP v16](https://doi.org/10.34885/egs6-cp24)

```sh
python literal_recovery.py older.csv wcvp.zip --later september.csv --id-column 한약재아이디 --name-column 학명목록 --encoding cp949 --binomials --output proposals.csv
```

| Input | SHA-256 |
| --- | --- |
| NIKOM, 2 December 2025 | `d030f80922526191bf41f096bfbde73660a4c13da9145e413f70071fd7917972` |
| NIKOM, 3 September 2026 | `33109eb1e32a3f5a2ae0f7a263d98d021fbae8798934f6776d46a3d3ec992727` |
| WCVP v16 ZIP | `d32ea2b3a85e489b14e83bcc9eae7274532e1d113753f7be290d4b2dfde573fa` |

[Project source](https://github.com/ByungwoongYoo/catalogue-name-repair) · [Report an issue](https://github.com/ByungwoongYoo/catalogue-name-repair/issues) · [MIT license](LICENSE)
