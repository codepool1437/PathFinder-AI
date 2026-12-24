"""Generate vectors for public curriculum titles only, using the local encoder."""

import json
from pathlib import Path

from .catalog import ROLES
from .config import EMBED


def main():
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(EMBED, device="cpu", trust_remote_code=False)
    queries = [role + " skills learning roadmap" for role in ROLES]
    vectors = model.encode(queries, normalize_embeddings=True).tolist()
    if any(len(v) != 768 for v in vectors):
        raise ValueError("Expected 768 dimensions. Check EMBEDDING_MODEL_NAME.")
    target = Path(__file__).with_name("role_vectors.json")
    target.write_text(
        json.dumps(
            {"model": EMBED, "roles": dict(zip(ROLES, vectors))}, allow_nan=False
        ),
        encoding="utf-8",
    )
    print(f"Saved {len(vectors)} public role vectors for Render.")


if __name__ == "__main__":
    main()
