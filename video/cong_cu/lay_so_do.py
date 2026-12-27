"""Lấy sơ đồ 1 từ file kết quả web xuất ra để vẽ cảnh mở đầu: python cong_cu/lay_so_do.py ket_qua_228.json"""
import json
import sys
from pathlib import Path

d = json.load(open(sys.argv[1], encoding="utf-8"))
m = [p for p in d["placements"] if p["marker_id"] == d["markers"][0]["marker_id"]]
manh = [{"co": p["size"], "d": [[round(x, 1), round(y, 1)] for x, y in p["vertices"]]} for p in m]
dt = lambda v: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(v, v[1:] + v[:1]))) / 2
manh.sort(key=lambda p: -dt(p["d"]))
dai = max(x for p in manh for x, _ in p["d"])
ra = Path(__file__).resolve().parent.parent / "src" / "so_do.json"
ra.write_text(json.dumps({"dai": dai, "kho": 1500, "manh": manh}), encoding="utf-8")
print(len(manh), "mảnh, dài", dai, {c: sum(p["co"] == c for p in manh) for c in "S M L XL".split()})
