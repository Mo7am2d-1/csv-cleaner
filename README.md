# CSV Cleaner

أداة سطر أوامر صغيرة بـ Python بتنضّف ملف CSV فوضوي، بتكتب نسخة نظيفة، وبتطبع تقرير بالأرقام: عملت إيه بالظبط.

مكتبات بايثون القياسية بس. مفيش `pip install` ولا أي حاجة تتحمّل. بتشتغل على Python 3.9 أو أحدث، وعلى ويندوز عادي.

## ليه الأداة دي؟

أي ملف جاي من Excel، أو من موقع، أو من حد تاني، بيوصلك غالبًا فيه: مسافات زيادة، عمود من غير اسم، عمودين بنفس الاسم، صفوف فاضية، صفوف مكررة، وصف ناقص خلية. بدل ما تصلّح ده بإيدك كل مرة، بتشغّل أمر واحد وبتشوف تقرير بكل اللي اتغيّر.

## التشغيل السريع

```
python clean_csv.py sample_messy.csv --case-col City --case title
```

هيكتب ملف اسمه `sample_messy_clean.csv` جنب الملف الأصلي، ويطبع تقرير زي اللي تحت.

## إيه اللي بيصلّحه

| المشكلة | مثال: قبل | بعد |
| --- | --- | --- |
| مسافات زيادة في اسم العمود | `  Name  ` | `Name` |
| مسافات زيادة أو متكررة في الخلية | `Ahmed   Ali ` | `Ahmed Ali` |
| اسم عمود فاضي | ` ` | `column_5` |
| اسم عمود مكرر (حتى لو الحروف مختلفة) | `City` و `city` | `City` و `city_2` |
| صف فاضي | `,,,,,` | بيتشال |
| صف مكرر بالكامل (بعد التنظيف) | نفس الصف مرتين | أول واحد بس |
| صف فيه خلايا أقل من الأعمدة | `Mona,mona@example.com` | يتكمّل بـ `""` |
| صف فيه خلايا أكتر من الأعمدة | خلية زيادة | الزيادة تتقص |
| حروف مش متوحدة في عمود واحد | `cairo`, `ALEX`, `Cairo` | `Cairo`, `Alex`, `Cairo` |

توحيد الحروف بيشتغل لما تطلبه انت بعمود معيّن (`--case-col` مع `--case`)، ومش بيلمس باقي الأعمدة.

## إيه اللي مش بيعمله

- ما بيغيّرش ترميز الملف. بيقرأ UTF-8 (و UTF-8 مع BOM كمان). لو ملفك بترميز تاني زي Windows-1256، حوّله الأول.
- ما بيدعمش غير الفاصلة `,`. مش بيخمّن لو الفاصل `;` أو tab.
- ما بيدمجش أعمدة، ما بيصلّحش تواريخ، ما بيتحققش من إيميلات ولا أرقام.
- بيمسح الصفوف المكررة لما تكون متطابقة بالكامل بس. مش بيدوّر على تكرار حسب عمود واحد (زي نفس الإيميل في صفين مختلفين).
- ما بيلمسش الملف الأصلي أبدًا. بيكتب ملف جديد، ولو الملف الجديد موجود بيتكتب من الأول.
- توحيد الحروف بيشتغل على عمود واحد في المرة الواحدة.
- الأسماء اللي بيولّدها زي `column_5` و `City_2` أسماء مؤقتة. لو تعرف الاسم الصح، غيّره بعد كده.

## على ويندوز

1. نزّل Python من [python.org](https://www.python.org/downloads/) وعلّم على **Add python.exe to PATH** وقت التثبيت.
2. افتح مجلد المشروع.
3. في شريط العنوان فوق، اكتب `cmd` واضغط Enter. (أو افتح PowerShell واعمل `cd` للمجلد.)
4. جرّب:

```
python clean_csv.py sample_messy.csv --case-col City --case title
```

لو ظهرت رسالة إن `python` مش معروف، جرّب `py` بدالها:

```
py clean_csv.py sample_messy.csv --case-col City --case title
```

5. هتلاقي `sample_messy_clean.csv` في نفس المجلد. افتحه بـ Excel أو Notepad.

## الخيارات

| الخيار | بيعمل إيه |
| --- | --- |
| `input` | مسار ملف CSV الفوضوي (مطلوب) |
| `-o`, `--output` | مسار الملف النظيف. الافتراضي: `<اسم الملف>_clean.csv` جنب الأصلي |
| `--dry-run` | يطبع التقرير ومعاينة للنتيجة من غير ما يكتب أي ملف |
| `--case-col` | العمود اللي عايز توحّد حروفه، بالاسم أو برقمه (يبدأ من 1) |
| `--case` | `lower` أو `upper` أو `title` (لازم مع `--case-col`) |
| `-h`, `--help` | يعرض المساعدة |

## مثال مخرجات حقيقية

الأمر:

```
python clean_csv.py sample_messy.csv --case-col City --case title
```

المخرجات:

```
Clean CSV report
----------------
Input:  sample_messy.csv
Output: sample_messy_clean.csv

  Headers fixed (extra spaces)               4
  Column names renamed (empty or duplicate)  2
  Blank rows removed                         3
  Duplicate rows removed                     1
  Rows with wrong cell count fixed           1
  Cells fixed (extra spaces)                 14
  Values re-cased in column 'City'           5

  Rows kept                                  6

Wrote 6 rows to sample_messy_clean.csv
```

والملف النظيف اللي اتكتب:

```
Name,E-mail,City,City_2,column_5,Score
Ahmed Ali,ahmed@example.com,Cairo,Cairo,,90
Mona Hassan,mona@example.com,Alex,,,85
karim youssef,karim@example.com,Giza,Giza,,70
Mona Hassan,mona@example.com,Alex,,,
Sara Adel,sara@example.com,Cairo,,,95
Nour,nour@example.com,Cairo,Cairo,,100
```

## الاختبارات

```
python -m unittest discover -s tests
```

26 اختبار، كلهم بيعدّوا:

```
..........................
----------------------------------------------------------------------
Ran 26 tests in 0.003s

OK
```

## الشرح سطر بسطر

الكود مشروح بالتفصيل في [EXPLAINED.md](EXPLAINED.md): كل جزء بيعمل إيه، وليه مكتوب بالشكل ده.

## الترخيص

MIT. شوف [LICENSE](LICENSE).

---

## English (short)

A small command-line CSV cleaner. Standard library only, Python 3.9+, works on Windows.

It fixes extra spaces in headers and cells, renames empty and duplicate column names, removes blank and fully duplicated rows, pads or trims rows with the wrong number of cells, and can normalise casing in one chosen column. It prints a report with a count for every fix, and it writes a new file; your input file is never modified. `--dry-run` shows the report and a preview without writing anything.

```
python clean_csv.py sample_messy.csv --case-col City --case title
python clean_csv.py sample_messy.csv --dry-run
python -m unittest discover -s tests
```

Not included: encoding conversion (UTF-8 only), other delimiters, date or email validation, deduplication by a single key column.

License: MIT.
