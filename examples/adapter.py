"""Convert rows from an independent application into a built-in mean interval."""

from statcore_labs import create_adapter


def from_rows(rows):
    return {"method": "ci.mean", "params": {"values": [row["score"] for row in rows]}}


scores = create_adapter(from_rows)
result = scores([{"score": 8}, {"score": 10}, {"score": 12}])
if result["status"] != "ok" or result["estimate"]["value"] != 10:
    raise ValueError("Unexpected interval estimate")
print(result.summary("id"))
