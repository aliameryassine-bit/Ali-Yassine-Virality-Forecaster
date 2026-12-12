"""Optional metadata-only overlap check. Do not fetch media or include records in the report."""

from pathlib import Path
import argparse
import hashlib
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from signals import verify


def audit(root):
    verify(root)
    file = root / "metadata.parquet"
    assert (
        hashlib.sha256(file.read_bytes()).hexdigest()
        == "ffeaafb1a8e27181d1869eab09c5ff0d6f371b4c5e2b9aa9f14b9e9977b59809"
    )
    m = pq.read_table(file, columns=["video_id"])
    for panel in ("small", "full"):
        v = pq.read_table(root / panel / "videos.parquet", columns=["video_id", "duration"])
        shared = v.filter(pc.is_in(v["video_id"], value_set=m["video_id"].cast(pa.string())))
        valid = sum(0 < (s or 0) <= 60 for s in shared["duration"].to_pylist())
        print(panel, len(m), len(shared), valid, "source rows / shared / positive up to 60s")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    audit(p.parse_args().data)
