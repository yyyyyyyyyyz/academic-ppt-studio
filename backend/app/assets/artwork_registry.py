"""Registry for pack-exclusive static artworks (zero cross-pack sharing guarantee)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict, List, Optional

ARTWORK_ROOT = Path(__file__).resolve().parent / "template_artwork"

PACK_ARTWORK_FILES: Dict[str, Dict[str, str]] = {
    "glassmorphism_lumen": {
        "cover": "pack_06/art_06_glass_sculpture.png",
        "prism_mesh": "pack_06/art_06_glass_prism_mesh.png",
        "wafer_core": "pack_06/art_06_glass_wafer_core.png",
    },
    "morandi_atelier": {
        "cover": "pack_07/art_07_nature_brain.png",
        "cell_pathway": "pack_07/art_07_nature_cell.png",
        "synapse_hub": "pack_07/art_07_nature_synapse.png",
    },
    "bento_grid_pro": {
        "cover": "pack_08/art_08_botanical_forest.png",
        "still_life": "pack_08/art_08_botanical_stilllife.png",
        "apotheca": "pack_08/art_08_botanical_apotheca.png",
    },
    "consulting_mental_models": {
        "cover": "pack_10/art_10_journal_coast.png",
        "window": "pack_10/art_10_journal_window.png",
        "lighthouse": "pack_10/art_10_journal_lighthouse.png",
        "sketchbook": "pack_10/art_10_journal_sketchbook.png",
    },
}


def get_pack_artwork(pack_key: str, slot: str = "cover") -> Optional[Path]:
    """Return the exclusive artwork file path for ``(pack_key, slot)`` if present on disk."""
    slots = PACK_ARTWORK_FILES.get((pack_key or "").strip())
    if not slots:
        return None
    rel = slots.get(slot) or next(iter(slots.values()), None)
    if not rel:
        return None
    cand = ARTWORK_ROOT / rel
    return cand if cand.is_file() else None


def verify_disjoint_pack_artworks() -> Dict[str, List[str]]:
    """Verify every registered pack artwork exists and no file or content hash is shared across packs."""
    seen_paths: Dict[str, str] = {}
    seen_hashes: Dict[str, str] = {}
    out: Dict[str, List[str]] = {}
    for pack_key, slots in PACK_ARTWORK_FILES.items():
        paths_for_pack: List[str] = []
        for slot, rel in slots.items():
            full = ARTWORK_ROOT / rel
            if not full.is_file():
                raise FileNotFoundError(f"Missing pack artwork {pack_key}.{slot}: {full}")
            if rel in seen_paths:
                raise AssertionError(f"Artwork {rel} shared between {seen_paths[rel]} and {pack_key}")
            seen_paths[rel] = pack_key
            digest = hashlib.md5(full.read_bytes()).hexdigest()
            if digest in seen_hashes and seen_hashes[digest] != pack_key:
                raise AssertionError(f"Artwork hash {digest} shared between {seen_hashes[digest]} and {pack_key}")
            seen_hashes[digest] = pack_key
            paths_for_pack.append(str(full))
        out[pack_key] = paths_for_pack
    return out
