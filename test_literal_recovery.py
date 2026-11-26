import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from zipfile import ZipFile

from literal_recovery import audit, main, read_records, reference_names


class RecoveryTests(unittest.TestCase):
    def test_package_example(self):
        base = Path(__file__).parent / "examples"
        output = io.StringIO()
        with redirect_stdout(output):
            main([str(base / "older.csv"), str(base / "reference.txt"),
                  "--later", str(base / "later.csv")])
        self.assertEqual(output.getvalue(), (base / "expected.csv").read_text(encoding="utf-8"))
        rows = list(csv.DictReader(io.StringIO(output.getvalue())))
        statuses = {(r["record_id"], r["old_spelling"]): (
            r["status"], r["candidate_count"], r["candidate"], r["in_later_record"]
        ) for r in rows}
        self.assertEqual(len(rows), 8)
        self.assertEqual(statuses["one", "Abela cali"], ("unique", "1", "Abelana cali", "true"))
        self.assertEqual(statuses["seven", "Abela cali"], ("unique", "1", "Abelana cali", "false"))
        self.assertEqual(statuses["two", "Etura solis"], ("ambiguous", "2", "", ""))
        self.assertEqual(statuses["three", "Oluma viris"], ("no_candidate", "0", "", ""))
        self.assertEqual(statuses["five", "Alpha NA"][0], "already_listed")
        self.assertEqual(statuses["six", "Dela rera"], ("unique", "1", "Delana renara", "true"))

    def test_preserve_existing_spelling_even_with_inverse(self):
        rows = list(audit({"A": {"Sola"}}, ["Sola", "Solana"], "na"))
        self.assertEqual(rows, [("A", "Sola", "already_listed", 1, "", "")])

    def test_case_sensitive_token(self):
        rows = list(audit({"A": {"Alpha x"}}, ["Alpha xNA"], "na"))
        self.assertEqual(rows[0][2], "no_candidate")

    def test_check_edition_ids_and_token(self):
        with self.assertRaises(ValueError):
            list(audit({"a": {"x"}}, ["x"], "na", {"b": {"x"}}))
        with self.assertRaises(ValueError):
            list(audit({"a": {"x"}}, ["x"], ""))

    def test_binomial_parser_and_wcvp_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            data = base / "list.csv"
            data.write_text('id,list\n1,"Abela cali Smith, ??, Abela cali Smith"\n', encoding="utf8")
            self.assertEqual(read_records(data, "id", "list", "utf8", True), {"1": {"Abela cali"}})
            data.write_text("id,list\n1,Abela cali\n1,Other name\n", encoding="utf8")
            with self.assertRaises(ValueError):
                read_records(data, "id", "list", "utf8", True)
            archive = base / "reference.zip"
            with ZipFile(archive, "w") as z:
                z.writestr("wcvp_names.csv", "genus|species\nAbelana|cali\nAbelana|\n")
            self.assertEqual(list(reference_names(archive)), ["Abelana cali"])


if __name__ == "__main__":
    unittest.main()
