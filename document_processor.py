import hashlib
from pathlib import Path
import pymupdf
from langchain_text_splitters import RecursiveCharacterTextSplitter


def digest(data):
    return hashlib.sha256(data).hexdigest()


def extract(data, name, encoder):
    # Split each page separately so citations always refer to a real page.
    def length(text):
        return len(encoder.tokenizer.encode(text, add_special_tokens=False))

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=min(200, encoder.max_seq_length - 2),
        chunk_overlap=30,
        length_function=length,
    )
    doc_id = digest(data)
    name = Path(name.replace("\\", "/")).name[:140]
    if not name.lower().endswith(".pdf") or b"%PDF-" not in data[:1024]:
        raise ValueError("Select a PDF file.")
    try:
        pdf = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise ValueError("Invalid PDF.") from exc
    rows, skipped = [], []
    with pdf:
        if pdf.needs_pass or not 0 < len(pdf) <= 100:
            raise ValueError("Use an unlocked PDF with 1–100 pages.")
        for i, page in enumerate(pdf, 1):
            text = " ".join(page.get_text(sort=True).split())
            if len(text) < 12:
                skipped.append(i)
                continue
            # Overlap keeps some context across chunk boundaries.
            for j, part in enumerate(splitter.split_text(text)):
                rows.append(
                    (
                        f"{doc_id}-{i}-{j}",
                        part,
                        dict(doc=doc_id, name=name, page=i, pages=len(pdf)),
                    )
                )
            if len(rows) > 500:
                raise ValueError("Too much text. Split the PDF into smaller files.")
    if not rows:
        raise ValueError("No readable text. Run OCR on this PDF first.")
    for _, _, meta in rows:
        meta["skipped"] = ", ".join(map(str, skipped))
    return rows
