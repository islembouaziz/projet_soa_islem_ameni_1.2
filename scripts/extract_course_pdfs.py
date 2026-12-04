"""Extract the supplied course PDFs, preserving PDF page numbers."""
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "pdf_text"
OUT.mkdir(parents=True, exist_ok=True)
for path in sorted(ROOT.glob("*.pdf")):
    reader = PdfReader(path)
    pages = [f"\n=== PAGE PDF {i} ===\n{p.extract_text() or ''}" for i, p in enumerate(reader.pages, 1)]
    (OUT / (path.stem + ".txt")).write_text("\n".join(pages), encoding="utf-8")
    print(f"{path.name}: {len(reader.pages)} pages")
