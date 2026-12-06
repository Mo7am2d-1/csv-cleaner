# -*- coding: utf-8 -*-
"""اختبارات clean_csv.py — تتشغّل بـ:

    python -m unittest discover -s tests
"""

import contextlib
import csv
import io
import os
import sys
import tempfile
import unittest

# بنضيف مجلد المشروع (اللي فوق مجلد tests) للمسار، عشان نقدر نستورد clean_csv
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_DIR)

import clean_csv  # noqa: E402  (الاستيراد بعد تعديل المسار، وده مقصود)


@contextlib.contextmanager
def quiet():
    """بتخفي أي طباعة من البرنامج وقت الاختبار، عشان مخرجات الاختبارات تفضل نضيفة."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        yield


class TestCollapseSpaces(unittest.TestCase):
    def test_trims_and_collapses(self):
        self.assertEqual(clean_csv.collapse_spaces("  Ahmed   Ali "), "Ahmed Ali")

    def test_plain_text_is_unchanged(self):
        self.assertEqual(clean_csv.collapse_spaces("Cairo"), "Cairo")

    def test_only_spaces_becomes_empty(self):
        self.assertEqual(clean_csv.collapse_spaces("   "), "")

    def test_tabs_count_as_spaces(self):
        self.assertEqual(clean_csv.collapse_spaces("a\t\tb"), "a b")


class TestCleanHeaders(unittest.TestCase):
    def test_extra_spaces_are_fixed(self):
        report = clean_csv.new_report()
        header = clean_csv.clean_headers(["  Name  ", " Score "], report)
        self.assertEqual(header, ["Name", "Score"])
        self.assertEqual(report["headers_fixed"], 2)

    def test_empty_name_gets_a_placeholder(self):
        report = clean_csv.new_report()
        header = clean_csv.clean_headers(["Name", "", "Score"], report)
        self.assertEqual(header, ["Name", "column_2", "Score"])
        self.assertEqual(report["columns_renamed"], 1)

    def test_duplicate_name_gets_a_number(self):
        report = clean_csv.new_report()
        header = clean_csv.clean_headers(["City", "City", "City"], report)
        self.assertEqual(header, ["City", "City_2", "City_3"])
        self.assertEqual(report["columns_renamed"], 2)

    def test_duplicates_are_case_insensitive(self):
        report = clean_csv.new_report()
        header = clean_csv.clean_headers(["City", "city"], report)
        self.assertEqual(header, ["City", "city_2"])


class TestCleanRows(unittest.TestCase):
    def test_blank_rows_are_removed(self):
        report = clean_csv.new_report()
        rows = clean_csv.clean_rows([["a", "b"], [], ["", "  "]], 2, report)
        self.assertEqual(rows, [["a", "b"]])
        self.assertEqual(report["blank_rows"], 2)

    def test_duplicate_rows_are_removed(self):
        report = clean_csv.new_report()
        rows = clean_csv.clean_rows(
            [["a", "b"], [" a ", "b "], ["c", "d"]], 2, report
        )
        self.assertEqual(rows, [["a", "b"], ["c", "d"]])
        self.assertEqual(report["duplicate_rows"], 1)

    def test_cells_are_trimmed(self):
        report = clean_csv.new_report()
        rows = clean_csv.clean_rows([["  a   b ", " c "]], 2, report)
        self.assertEqual(rows, [["a b", "c"]])
        self.assertEqual(report["cells_fixed"], 2)

    def test_short_rows_are_padded(self):
        report = clean_csv.new_report()
        rows = clean_csv.clean_rows([["a", "b", "c"], ["d"]], 3, report)
        self.assertEqual(rows, [["a", "b", "c"], ["d", "", ""]])
        self.assertEqual(report["ragged_rows"], 1)

    def test_long_rows_are_cut(self):
        report = clean_csv.new_report()
        rows = clean_csv.clean_rows([["a", "b", "extra"]], 2, report)
        self.assertEqual(rows, [["a", "b"]])
        self.assertEqual(report["ragged_rows"], 1)

    def test_duplicate_rows_do_not_inflate_the_cell_count(self):
        # الصف المكرر بيتشال، فخلاياه ماينفعش تتعدّ في التقرير
        report = clean_csv.new_report()
        clean_csv.clean_rows([[" a "], [" a "]], 1, report)
        self.assertEqual(report["cells_fixed"], 1)
        self.assertEqual(report["duplicate_rows"], 1)


class TestFindColumn(unittest.TestCase):
    def setUp(self):
        self.header = ["Name", "E-mail", "City"]

    def test_find_by_name_ignores_case(self):
        self.assertEqual(clean_csv.find_column(self.header, "city"), 2)

    def test_find_by_number(self):
        self.assertEqual(clean_csv.find_column(self.header, "1"), 0)

    def test_unknown_name_raises(self):
        with self.assertRaises(ValueError):
            clean_csv.find_column(self.header, "Phone")

    def test_number_out_of_range_raises(self):
        with self.assertRaises(ValueError):
            clean_csv.find_column(self.header, "9")


class TestApplyCase(unittest.TestCase):
    def test_title(self):
        report = clean_csv.new_report()
        rows = [["cairo"], ["ALEX"], ["Cairo"]]
        clean_csv.apply_case(rows, 0, "title", report)
        self.assertEqual(rows, [["Cairo"], ["Alex"], ["Cairo"]])
        self.assertEqual(report["case_changes"], 2)

    def test_lower(self):
        rows = [["Cairo"], ["ALEX"]]
        clean_csv.apply_case(rows, 0, "lower", clean_csv.new_report())
        self.assertEqual(rows, [["cairo"], ["alex"]])

    def test_upper(self):
        rows = [["cairo"]]
        clean_csv.apply_case(rows, 0, "upper", clean_csv.new_report())
        self.assertEqual(rows, [["CAIRO"]])


class TestMain(unittest.TestCase):
    """اختبار كامل: نكتب ملف فوضوي في مجلد مؤقت ونشغّل البرنامج عليه."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.input_path = os.path.join(self.folder, "messy.csv")
        self.output_path = os.path.join(self.folder, "clean.csv")

        with open(self.input_path, "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["  Name  ", " City ", ""])
            writer.writerow(["  Ahmed   Ali ", " cairo ", ""])
            writer.writerow(["Ahmed   Ali", "cairo", ""])   # مكرر بعد التنظيف
            writer.writerow([])                             # صف فاضي
            writer.writerow(["Mona", "ALEX", ""])

    def test_cleaning_writes_a_clean_file(self):
        with quiet():
            exit_code = clean_csv.main(
                [self.input_path, "-o", self.output_path, "--case-col", "City", "--case", "title"]
            )
        self.assertEqual(exit_code, 0)

        with open(self.output_path, "r", encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))

        self.assertEqual(rows[0], ["Name", "City", "column_3"])
        self.assertEqual(rows[1], ["Ahmed Ali", "Cairo", ""])
        self.assertEqual(rows[2], ["Mona", "Alex", ""])
        self.assertEqual(len(rows), 3)

    def test_dry_run_writes_nothing(self):
        with quiet():
            exit_code = clean_csv.main([self.input_path, "-o", self.output_path, "--dry-run"])
        self.assertEqual(exit_code, 0)
        self.assertFalse(os.path.exists(self.output_path))

    def test_missing_file_returns_error(self):
        # بنخفي رسالة الخطأ المتوقعة عشان مخرجات الاختبارات تفضل نضيفة
        with contextlib.redirect_stderr(io.StringIO()):
            exit_code = clean_csv.main([os.path.join(self.folder, "nope.csv")])
        self.assertEqual(exit_code, 1)

    def test_default_output_name(self):
        self.assertEqual(
            clean_csv.default_output_path(os.path.join("data", "messy.csv")),
            os.path.join("data", "messy_clean.csv"),
        )


class TestSampleFile(unittest.TestCase):
    """نتأكد إن ملف المثال اللي في المشروع بيتنضّف زي ما المفروض."""

    def test_sample_runs_and_is_clean(self):
        sample = os.path.join(PROJECT_DIR, "sample_messy.csv")
        output = os.path.join(tempfile.mkdtemp(), "sample_clean.csv")

        with quiet():
            exit_code = clean_csv.main(
                [sample, "-o", output, "--case-col", "City", "--case", "title"]
            )
        self.assertEqual(exit_code, 0)

        with open(output, "r", encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))

        self.assertEqual(rows[0], ["Name", "E-mail", "City", "City_2", "column_5", "Score"])
        self.assertEqual(len(rows), 7)  # سطر الأعمدة + 6 صفوف

        for row in rows:
            for cell in row:
                self.assertEqual(cell, clean_csv.collapse_spaces(cell))


if __name__ == "__main__":
    unittest.main()
