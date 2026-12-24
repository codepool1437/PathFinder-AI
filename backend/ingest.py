"""Only the explicitly selected public reference documents can enter the index."""

from hashlib import sha256

from pypdf import PdfReader

from .briefs import GUIDES
from .catalog import LABS
from .config import NAMESPACE, ROOT
from .providers import vector_client

FILES = [
    "data-analyst.pdf",
    "ai-data-scientist.pdf",
    "data-science-roadmap.pdf",
    "WEF_Future_of_Jobs_Report_2025.pdf",
]


def chunks():
    for role, section in GUIDES.items():
        yield {
            "source": "PathFinder:" + role,
            "text": role + " — " + section + " " + LABS[role],
        }
    for name in FILES:
        if not (ROOT / "data" / name).is_file():
            continue
        for number, page in enumerate(PdfReader(ROOT / "data" / name).pages, 1):
            text = " ".join((page.extract_text() or "").split())
            for i in range(0, len(text), 800):
                chunk = text[i : i + 950]
                if len(chunk) > 40:
                    yield {"source": f"{name} p.{number}", "text": chunk}


def main():
    index, model = vector_client()
    rows = list(chunks())
    for start in range(0, len(rows), 32):
        batch = rows[start : start + 32]
        vectors = model.encode([r["text"] for r in batch], normalize_embeddings=True)
        index.upsert(
            vectors=[
                {
                    "id": sha256(str(r).encode()).hexdigest(),
                    "values": v.tolist(),
                    "metadata": r,
                }
                for r, v in zip(batch, vectors)
            ],
            namespace=NAMESPACE,
        )
    print(f"Indexed {len(rows)} passages into {NAMESPACE}")


if __name__ == "__main__":
    main()
