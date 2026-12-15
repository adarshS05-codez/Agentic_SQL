import csv
import uuid
from pathlib import Path
from fastapi import UploadFile, HTTPException, status
import pandas as pd

UPLOAD_DIR = Path("uploads")
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10MB


def save_uploaded_file(file: UploadFile) -> tuple[Path, str]:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Only CSV (.csv) and Excel (.xlsx) are allowed.",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}_{Path(file.filename).name}"
    file_path = UPLOAD_DIR / safe_name

    contents = file.file.read()
    if not contents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds maximum size of 10MB ({len(contents) / (1024 * 1024):.1f}MB uploaded).",
        )

    file_path.write_bytes(contents)
    return file_path, file.filename


def _detect_csv_delimiter(file_path: Path, encoding: str) -> str:
    try:
        sample = file_path.read_text(encoding=encoding, errors="replace")[:4096]
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        return dialect.delimiter
    except Exception:
        return ","


def parse_file_to_dataframe(file_path: Path) -> pd.DataFrame:
    """Read original CSV/Excel safely without mutating the source file."""
    ext = file_path.suffix.lower()
    if ext == ".xlsx":
        try:
            df = pd.read_excel(file_path)
            if df.empty and len(df.columns) == 0:
                raise ValueError("Excel sheet is empty.")
            return df
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Could not parse Excel file: {e}")

    if ext == ".csv":
        last_err = None
        for enc in ("utf-8-sig", "utf-8", "latin1"):
            try:
                sep = _detect_csv_delimiter(file_path, enc)
                df = pd.read_csv(file_path, encoding=enc, sep=sep)
                if len(df.columns) == 0:
                    raise ValueError("CSV contains no columns.")
                return df
            except Exception as e:
                last_err = e
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Could not parse CSV file: {last_err}")

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported format: {ext}")
