"""Audit dictionary candidates under a hypothesized case-sensitive substring loss."""
import argparse
import csv
import io
import re
import sys
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile


BINOMIAL = re.compile(r"^\s*([A-Z][a-z]+ [a-z][a-z-]*)(?=[\s.,;()/]|$)")
FIELDNAMES = ["record_id", "old_spelling", "status", "candidate_count",
              "candidate", "in_later_record"]


def read_records(path, id_column, name_column, encoding, binomials):
    records = defaultdict(set)
    with path.open(encoding=encoding, newline="") as stream:
        reader = csv.DictReader(stream)
        if not {id_column, name_column}.issubset(reader.fieldnames or []):
            raise ValueError(f"Missing ID or name column in {path.name}")
        for lineno, row in enumerate(reader, 2):
            key = (row.get(id_column) or "").strip()
            value = row.get(name_column)
            if not key or value is None or None in row:
                raise ValueError(f"Invalid CSV row {lineno} in {path.name}")
            if binomials and key in records:
                raise ValueError(f"Duplicate source record ID at row {lineno} in {path.name}")
            names = records[key]
            if binomials:
                names.update(m[1] for part in value.split(",") if (m := BINOMIAL.match(part)))
            elif value.strip():
                names.add(value.strip())
    return dict(records)


def reference_names(path):
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive, archive.open("wcvp_names.csv") as member:
            with io.TextIOWrapper(member, encoding="utf-8-sig", newline="") as text:
                reader = csv.DictReader(text, delimiter="|")
                if not {"genus", "species"}.issubset(reader.fieldnames or []):
                    raise ValueError("WCVP reference lacks genus/species columns")
                for row in reader:
                    if row["genus"] and row["species"]:
                        yield row["genus"] + " " + row["species"]
    else:
        with path.open(encoding="utf-8-sig") as text:
            for line in text:
                if line.strip():
                    yield line.strip()


def audit(records, reference, token, later_records=None):
    if not token:
        raise ValueError("The deletion token must contain at least one character")
    if later_records is not None and records.keys() != later_records.keys():
        difference = len(records.keys() ^ later_records.keys())
        raise ValueError(f"Editions differ by {difference} record IDs")
    query = {spelling for names in records.values() for spelling in names}
    exact = set()
    inverses = defaultdict(set)
    for name in reference:
        if name in query:
            exact.add(name)
        if token in name:
            shortened = name.replace(token, "")
            if shortened in query:
                inverses[shortened].add(name)
    for key, names in sorted(records.items()):
        for spelling in sorted(names):
            alternatives = inverses.get(spelling, set())
            candidate = ""
            if spelling in exact:
                status = "already_listed"
            elif not alternatives:
                status = "no_candidate"
            elif len(alternatives) > 1:
                status = "ambiguous"
            else:
                status = "unique"
                candidate = next(iter(alternatives))
            outcome = ""
            if candidate and later_records is not None:
                outcome = str(candidate in later_records[key]).lower()
            yield (key, spelling, status, len(alternatives), candidate, outcome)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path, help="CSV containing record IDs and observed spellings")
    cli.add_argument("reference", type=Path, help="UTF-8 reference names, one per line, or a WCVP names ZIP")
    cli.add_argument("--later", type=Path, help="Optional second-edition CSV with the same schema and IDs")
    cli.add_argument("--token", default="na", help="Literal substring hypothesized to have been deleted")
    cli.add_argument("--id-column", default="record_id")
    cli.add_argument("--name-column", default="spelling")
    cli.add_argument("--encoding", default="utf-8-sig", help="Encoding of the record CSVs")
    cli.add_argument("--later-encoding", help="Different encoding for the later CSV if required")
    cli.add_argument("--binomials", action="store_true",
                     help="Read one row per ID; parse the first binomial of each comma-separated item")
    cli.add_argument("--output", type=Path, help="New UTF-8 CSV to create; default is standard output")
    args = cli.parse_args(argv)
    before = read_records(args.records, args.id_column, args.name_column, args.encoding, args.binomials)
    after = None
    if args.later:
        after = read_records(args.later, args.id_column, args.name_column,
                             args.later_encoding or args.encoding, args.binomials)
    results = list(audit(before, reference_names(args.reference), args.token, after))
    def write(stream):
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(FIELDNAMES)
        out.writerows(results)
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            write(stream)
    else:
        write(sys.stdout)


if __name__ == "__main__":
    main()
