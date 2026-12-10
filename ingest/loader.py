from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass(frozen=True)
class Document:
    source: str  # path relative to the docs folder
    text: str


def load_documents(docs_dir: Path) -> list[Document]:
    docs = []
    for path in sorted(docs_dir.rglob("*")):
        suffix = path.suffix.lower()
        if suffix in (".md", ".markdown", ".txt"):
            text = path.read_text(encoding="utf-8")
        elif suffix == ".pdf":
            text = "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
        else:
            continue
        if text.strip():
            docs.append(Document(path.relative_to(docs_dir).as_posix(), text))
    if not docs:
        raise FileNotFoundError(f"No .md, .txt or .pdf documents found in {docs_dir}")
    return docs
