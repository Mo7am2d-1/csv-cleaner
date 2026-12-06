#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clean_csv.py - ينظّف ملف CSV فوضوي ويكتب نسخة نظيفة مع تقرير قصير.

أمثلة:
    python clean_csv.py sample_messy.csv
    python clean_csv.py sample_messy.csv -o clean.csv
    python clean_csv.py sample_messy.csv --dry-run
    python clean_csv.py sample_messy.csv --case-col City --case title

مكتبات بايثون القياسية فقط (csv, argparse, os, sys).
يعمل على Python 3.9 أو أحدث.
"""

import argparse
import csv
import os
import sys


# ---------------------------------------------------------------------------
# 1) تنظيف النص
# ---------------------------------------------------------------------------
def collapse_spaces(text):
    """تشيل المسافات الزايدة من أول وآخر النص، وتحوّل أي مسافات متكررة جوّه النص لمسافة واحدة.

    "  Ahmed   Ali "  ->  "Ahmed Ali"

    split() من غير وسيط بتقسّم على أي مسافة (مسافة عادية، تاب، سطر جديد)،
    و join بترجّعهم بمسافة واحدة بينهم.
    """
    return " ".join(text.split())


# ---------------------------------------------------------------------------
# 2) أسماء الأعمدة
# ---------------------------------------------------------------------------
def clean_headers(header, report):
    """ترجّع قائمة أسماء أعمدة نظيفة، وتحدّث العدادات في report."""
    cleaned = []
    used = set()  # كل الأسماء اللي استخدمناها، بحروف صغيرة

    for position, raw_name in enumerate(header, start=1):
        name = collapse_spaces(raw_name)

        # الاسم اتغيّر؟ (مسافات زيادة في الأول/الآخر أو مسافات متكررة)
        if name != raw_name:
            report["headers_fixed"] += 1

        # اسم فاضي؟ نديله اسم مؤقت مبني على مكانه: column_3
        if name == "":
            name = "column_{}".format(position)
            report["columns_renamed"] += 1

        # الاسم مستخدم قبل كده؟ نزوّد رقم في آخره: City -> City_2 -> City_3
        # بنقارن بحروف صغيرة عشان "City" و "city" نعتبرهم نفس الاسم
        if name.lower() in used:
            base = name
            counter = 2
            while "{}_{}".format(base, counter).lower() in used:
                counter += 1
            name = "{}_{}".format(base, counter)
            report["columns_renamed"] += 1

        used.add(name.lower())
        cleaned.append(name)

    return cleaned


def find_column(header, column):
    """تلاقي مكان العمود من اسمه أو من رقمه (الترقيم يبدأ من 1).

    بترجّع رقم العمود اللي بيبدأ من 0، عشان نستخدمه في القوايم.
    """
    text = column.strip()

    # المستخدم كتب رقم؟ نستخدمه زي ما هو
    if text.isdigit():
        index = int(text) - 1
        if index < 0 or index >= len(header):
            raise ValueError(
                "column number {} does not exist, this file has {} columns".format(
                    text, len(header)
                )
            )
        return index

    # المستخدم كتب اسم؟ بندوّر عليه من غير تفريق بين حروف كبيرة وصغيرة
    for index, name in enumerate(header):
        if name.lower() == text.lower():
            return index

    raise ValueError("no column named {!r} in this file".format(column))


# ---------------------------------------------------------------------------
# 3) الصفوف
# ---------------------------------------------------------------------------
def clean_rows(rows, width, report):
    """تنضّف الصفوف: تشيل الفاضي والمكرر، وتظبّط عدد الخلايا والمسافات."""
    cleaned = []
    seen_rows = set()  # الصفوف اللي شفناها بعد التنظيف، عشان نمسك المكرر

    for row in rows:
        # صف فاضي (كل خلاياه فاضية أو مسافات بس)؟ نشيله
        if all(cell.strip() == "" for cell in row):
            report["blank_rows"] += 1
            continue

        # عدد الخلايا مش قد عدد الأعمدة؟ نكمّل الفاضي أو نقص الزيادة
        if len(row) != width:
            if len(row) < width:
                row = row + [""] * (width - len(row))
            else:
                row = row[:width]
            report["ragged_rows"] += 1

        # ننضّف كل خلية، ونعدّ الخلايا اللي اتغيّرت
        fixed_in_row = 0
        new_row = []
        for cell in row:
            new_cell = collapse_spaces(cell)
            if new_cell != cell:
                fixed_in_row += 1
            new_row.append(new_cell)

        # الصف ده نسخة من صف سبق؟ نشيله
        key = tuple(new_row)
        if key in seen_rows:
            report["duplicate_rows"] += 1
            continue
        seen_rows.add(key)

        # بنعدّ الخلايا اللي اتغيّرت بس في الصفوف اللي هنكتبها فعلاً
        report["cells_fixed"] += fixed_in_row
        cleaned.append(new_row)

    return cleaned


def apply_case(rows, index, mode, report):
    """توحّد شكل الحروف في عمود واحد: lower أو upper أو title."""
    for row in rows:
        old_value = row[index]

        if mode == "lower":
            new_value = old_value.lower()
        elif mode == "upper":
            new_value = old_value.upper()
        else:  # title
            new_value = old_value.title()

        if new_value != old_value:
            row[index] = new_value
            report["case_changes"] += 1


# ---------------------------------------------------------------------------
# 4) القراءة والكتابة
# ---------------------------------------------------------------------------
def read_rows(path):
    """تقرأ الملف وترجّع كل صف كقايمة من النصوص.

    utf-8-sig معناها: لو الملف فيه BOM في أوله (زي ملفات Excel) نشيله بدل ما يخرب أول اسم عمود.
    newline="" شرط من بايثون نفسها لما نستخدم وحدة csv.
    """
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        return list(reader)


def write_rows(path, header, rows):
    """تكتب ملف CSV نظيف: سطر أسماء الأعمدة الأول، وبعده الصفوف."""
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def default_output_path(input_path):
    """اسم ملف النتيجة لو المستخدم ماختارش اسم: data.csv -> data_clean.csv"""
    folder, filename = os.path.split(input_path)
    name, _extension = os.path.splitext(filename)
    return os.path.join(folder, name + "_clean.csv")


# ---------------------------------------------------------------------------
# 5) التقرير
# ---------------------------------------------------------------------------
def new_report():
    """عدادات التقرير كلها بتبدأ من صفر."""
    return {
        "headers_fixed": 0,
        "columns_renamed": 0,
        "blank_rows": 0,
        "duplicate_rows": 0,
        "ragged_rows": 0,
        "cells_fixed": 0,
        "case_changes": 0,
        "case_column": "",
        "rows_kept": 0,
    }


def format_report(report, input_path, output_path, dry_run):
    """تجهّز نص التقرير كسطور جاهزة للطبع."""
    lines = ["Clean CSV report", "----------------"]
    lines.append("Input:  {}".format(input_path))
    if dry_run:
        lines.append("Output: (dry run, nothing written)")
    else:
        lines.append("Output: {}".format(output_path))
    lines.append("")

    # (الوصف، الرقم) وبعدين نصفّهم في عمودين عشان التقرير يبان مرتب
    items = [
        ("Headers fixed (extra spaces)", report["headers_fixed"]),
        ("Column names renamed (empty or duplicate)", report["columns_renamed"]),
        ("Blank rows removed", report["blank_rows"]),
        ("Duplicate rows removed", report["duplicate_rows"]),
        ("Rows with wrong cell count fixed", report["ragged_rows"]),
        ("Cells fixed (extra spaces)", report["cells_fixed"]),
    ]

    if report["case_column"]:
        items.append(
            (
                "Values re-cased in column '{}'".format(report["case_column"]),
                report["case_changes"],
            )
        )

    for label, value in items:
        lines.append("  {:<42} {}".format(label, value))

    lines.append("")
    lines.append("  {:<42} {}".format("Rows kept", report["rows_kept"]))
    return "\n".join(lines)


def print_preview(header, rows, limit=10):
    """تطبع أول شوية صفوف من النتيجة، عشان تشوف الشكل قبل ما تكتب أي ملف."""
    print("  " + " | ".join(header))
    for row in rows[:limit]:
        print("  " + " | ".join(row))
    if len(rows) > limit:
        print("  ... and {} more rows".format(len(rows) - limit))


# ---------------------------------------------------------------------------
# 6) البرنامج نفسه
# ---------------------------------------------------------------------------
def main(argv=None):
    """نقطة البداية: نقرأ الأوامر، ننضّف، نطبع التقرير، ونكتب الملف."""
    parser = argparse.ArgumentParser(
        prog="clean_csv.py",
        description="Clean a messy CSV file and write a clean copy plus a short report.",
    )
    parser.add_argument("input", help="path to the messy CSV file")
    parser.add_argument(
        "-o",
        "--output",
        help="where to write the clean file (default: <name>_clean.csv next to the input)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show the report and a preview, but do not write any file",
    )
    parser.add_argument(
        "--case-col",
        help="column to re-case, by name or by 1-based number (needs --case)",
    )
    parser.add_argument(
        "--case",
        choices=["lower", "upper", "title"],
        help="how to re-case that column (needs --case-col)",
    )
    args = parser.parse_args(argv)

    # الاتنين لازم يشتغلوا مع بعض، أو مفيش ولا واحد فيهم
    if bool(args.case_col) != bool(args.case):
        parser.error("--case-col and --case must be used together")

    if not os.path.isfile(args.input):
        print("Error: file not found: {}".format(args.input), file=sys.stderr)
        return 1

    rows = read_rows(args.input)
    if not rows:
        print("Error: the file is empty: {}".format(args.input), file=sys.stderr)
        return 1

    report = new_report()

    header = clean_headers(rows[0], report)          # أول صف = أسماء الأعمدة
    data = clean_rows(rows[1:], len(header), report)  # الباقي = البيانات

    if args.case_col:
        try:
            index = find_column(header, args.case_col)
        except ValueError as error:
            print("Error: {}".format(error), file=sys.stderr)
            return 1
        report["case_column"] = header[index]
        apply_case(data, index, args.case, report)

    report["rows_kept"] = len(data)
    output_path = args.output or default_output_path(args.input)

    print(format_report(report, args.input, output_path, args.dry_run))

    if args.dry_run:
        print("")
        print("Preview of the clean file (first 10 rows):")
        print_preview(header, data)
        print("")
        print("Dry run: no files were written.")
    else:
        write_rows(output_path, header, data)
        print("")
        print("Wrote {} rows to {}".format(len(data), output_path))

    return 0


if __name__ == "__main__":
    sys.exit(main())
