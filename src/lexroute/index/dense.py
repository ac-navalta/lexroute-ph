"""Dense index over every unit of a corpus version (Build specs: Dense index; P1.6).

Built on Colab with the optional `dense` extra (sentence-transformers, faiss-cpu):
`pip install "lexroute[dense] @ git+...@<tag>"`. Nothing here imports torch,
sentence-transformers or faiss at module level, so CI (which never installs the
extra) can import and test this module with a fake encoder.

Files in index/dense_vN/:
* embeddings.npy: little-endian float32, one L2-normalized row per unit
* faiss.index:    the same rows in an exact inner-product index (IndexFlatIP)
* units.jsonl:    unit_id, cite_id, type, in index order (same order as BM25)
* meta.json:      embedder, revision, dimension, max length, versions, GPU, corpus hashes

Search is the exact inner product over embeddings.npy, highest first, ties by
unit_id: the same ranking IndexFlatIP gives, without needing faiss at query time.
GPU arithmetic differs between GPU types, so a rebuild is not expected to be
byte-identical; meta.json names the GPU it ran on.
"""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from lexroute.index import Unit, dump_json, read_units, units_lines, write_lines, write_text

FORMAT = "lexroute-dense-v1"
META, UNITS, EMBEDDINGS, FAISS = "meta.json", "units.jsonl", "embeddings.npy", "faiss.index"
EXTRA_MODULES = ("sentence_transformers", "faiss")
DTYPE = np.dtype("<f4")


class Encoder(Protocol):
    """Turns texts into L2-normalized float32 rows."""

    def encode(self, texts: Sequence[str]) -> np.ndarray: ...

    def info(self) -> dict[str, Any]: ...


def extra_installed() -> bool:
    """True when the `dense` extra's packages can be imported."""
    return all(importlib.util.find_spec(m) is not None for m in EXTRA_MODULES)


def cuda_available() -> bool:
    if importlib.util.find_spec("torch") is None:
        return False
    import torch  # optional and heavy: only imported when asked

    return bool(torch.cuda.is_available())


def why_unavailable() -> str | None:
    """None if a dense build can run here; otherwise the reason."""
    if not extra_installed():
        return "the `dense` extra (sentence-transformers, faiss-cpu) is not installed"
    if not cuda_available():
        return "no CUDA GPU"
    return None


class SentenceTransformerEncoder:  # pragma: no cover - needs the extra and the model (gpu tests)
    """bge-m3 (or another `index.embedder`) through sentence-transformers."""

    def __init__(self, model_name: str, device: str | None = None, batch_size: int = 32):
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.batch_size = batch_size
        self.model = SentenceTransformer(model_name, device=device)

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        emb = self.model.encode(
            list(texts),
            batch_size=self.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=len(texts) > 1000,
        )
        return np.asarray(emb, dtype=DTYPE)

    def _dimension(self) -> int:
        # sentence-transformers 5 renamed get_sentence_embedding_dimension (a FutureWarning
        # on Colab, 2026-11-04); use the new name when it exists.
        get = getattr(self.model, "get_embedding_dimension", None)
        return get() if get else self.model.get_sentence_embedding_dimension()

    def info(self) -> dict[str, Any]:
        import faiss
        import sentence_transformers
        import torch

        try:
            from huggingface_hub import snapshot_download

            revision = Path(snapshot_download(self.model_name, local_files_only=True)).name
        except Exception:  # the revision is recorded when it can be found
            revision = "unknown"
        return {
            "embedder": self.model_name,
            "revision": revision,
            "dim": int(self._dimension()),
            "max_seq_length": int(self.model.max_seq_length),
            "normalized": True,
            "device": str(self.model.device),
            "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
            "versions": {
                "sentence_transformers": sentence_transformers.__version__,
                "torch": torch.__version__,
                "faiss": getattr(faiss, "__version__", "unknown"),
            },
        }


def check_embeddings(emb: np.ndarray, n: int) -> np.ndarray:
    emb = np.asarray(emb)
    if emb.ndim != 2 or emb.shape[0] != n:
        raise ValueError(f"encoder returned shape {emb.shape}, expected ({n}, dim)")
    emb = emb.astype(DTYPE, copy=False)
    norms = np.linalg.norm(emb, axis=1)
    if not np.allclose(norms, 1.0, atol=1e-3):
        raise ValueError("embeddings are not L2-normalized")
    return emb


def write(
    units: Sequence[Unit],
    encoder: Encoder,
    out_dir: Path,
    version: str,
    sources: list[dict[str, Any]],
    *,
    with_faiss: bool = True,
) -> dict[str, Any]:
    """Embed every unit and write the index files into an existing, empty directory."""
    emb = check_embeddings(encoder.encode([u.text for u in units]), len(units))
    np.save(out_dir / EMBEDDINGS, emb, allow_pickle=False)
    if with_faiss:  # pragma: no cover - faiss is only in the `dense` extra
        import faiss

        index = faiss.IndexFlatIP(emb.shape[1])
        index.add(emb)
        faiss.write_index(index, str(out_dir / FAISS))
    write_lines(out_dir / UNITS, units_lines(units))
    meta = {
        "format": FORMAT,
        "version": version,
        "n_units": len(units),
        **encoder.info(),
        "sources": sources,
    }
    write_text(out_dir / META, dump_json(meta))
    return meta


@dataclass(frozen=True)
class Hit:
    unit_id: str
    cite_id: str
    score: float


class DenseIndex:
    def __init__(self, unit_ids: list[str], cite_ids: list[str], emb: np.ndarray, meta=None):
        self.unit_ids, self.cite_ids, self.emb = unit_ids, cite_ids, emb
        self.meta = meta or {}
        order = sorted(range(len(unit_ids)), key=lambda i: unit_ids[i])
        self._uid_rank = np.empty(len(unit_ids), dtype=np.int64)
        self._uid_rank[order] = np.arange(len(unit_ids))

    def __len__(self) -> int:
        return len(self.unit_ids)

    @classmethod
    def load(cls, directory: Path) -> DenseIndex:
        meta = json.loads((directory / META).read_text(encoding="utf-8"))
        if meta.get("format") != FORMAT:
            raise ValueError(f"{directory}: not a {FORMAT} index (format {meta.get('format')!r})")
        units = read_units(directory / UNITS)
        emb = np.load(directory / EMBEDDINGS, allow_pickle=False)
        if emb.shape[0] != len(units) or len(units) != meta["n_units"]:
            raise ValueError(f"{directory}: file counts do not match meta.json")
        return cls([u["unit_id"] for u in units], [u["cite_id"] for u in units], emb, meta)

    def search(self, query_vec: np.ndarray, k: int = 100) -> list[Hit]:
        q = np.asarray(query_vec, dtype=DTYPE).reshape(-1)
        scores = self.emb @ q
        order = np.lexsort((self._uid_rank, -scores))[:k]
        return [Hit(self.unit_ids[i], self.cite_ids[i], float(scores[i])) for i in order]
