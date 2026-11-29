"""Local registry of generated PDF reports, used for QR / report ID lookup."""
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from modules import report_generator

DB_PATH = Path("data") / "proofpixel.db"
LIMITATION = (
    "Lookup works only for reports generated on this computer. A match shows that the ID and "
    "file hash were recorded here; it does not prove the PDF was not edited or the image is true."
)
FIELDS = ("report_id", "analysed_at", "file_name", "sha256", "overall")


def _connect(db_path):
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS reports (report_id TEXT PRIMARY KEY, "
                "analysed_at TEXT, file_name TEXT, sha256 TEXT, overall TEXT)")
    return con


def save_report(result, db_path=None):
    row = (str(result["report_id"]), str(result["analysed_at"]),
           str(result["file"]["original_name"]), str(result["file"]["sha256"]),
           str(result["overall"]))
    with closing(_connect(db_path)) as con, con:
        con.execute("INSERT OR REPLACE INTO reports VALUES (?, ?, ?, ?, ?)", row)


def extract_report_id(text):
    """Accept a plain report ID or the full text read from the QR code."""
    found = re.search(r"^ID:\s*(.+)$", text, flags=re.M)
    return (found.group(1) if found else text).strip()


def find_report(text, db_path=None):
    with closing(_connect(db_path)) as con:
        row = con.execute("SELECT * FROM reports WHERE report_id = ?",
                          (extract_report_id(text),)).fetchone()
    return {key: row[key] for key in FIELDS} if row else None


def build_and_register(result, image_bytes):
    """Build the PDF and remember it. A storage problem never blocks the PDF."""
    pdf = report_generator.build_pdf(result, image_bytes)
    try:
        save_report(result)
    except (sqlite3.Error, OSError) as error:
        print("Report was not saved for lookup:", error)
    return pdf
