"""
API 키 발급 전 화면 확인용 '가상 샘플' data.json 생성기.
실제 통계가 아닙니다. 키를 등록하고 Actions를 한 번 돌리면 실제 데이터로 바뀝니다.
"""
import json, os, random, math

random.seed(7)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dates = [f"{y}-{m:02d}" for y in range(2013, 2027) for m in range(1, 13)]
dates = dates[: dates.index("2026-10") + 1]

# (지역명, 연 기대상승률, 연 변동성, 공통요인 민감도)
regions = [
    ("전국", 0.025, 0.03, 0.8), ("수도권", 0.035, 0.04, 1.0), ("서울", 0.05, 0.05, 1.1),
    ("서울>강남구", 0.065, 0.06, 1.2), ("서울>서초구", 0.063, 0.06, 1.2),
    ("서울>송파구", 0.06, 0.065, 1.25), ("서울>용산구", 0.058, 0.06, 1.15),
    ("서울>성동구", 0.06, 0.065, 1.2), ("서울>마포구", 0.055, 0.06, 1.15),
    ("서울>강동구", 0.05, 0.065, 1.2), ("서울>노원구", 0.03, 0.06, 1.0),
    ("경기", 0.03, 0.045, 1.0), ("경기>수원시>영통구", 0.035, 0.055, 1.05),
    ("경기>수원시>장안구", 0.025, 0.05, 0.95), ("경기>성남시>분당구", 0.05, 0.06, 1.15),
    ("경기>용인시>수지구", 0.04, 0.06, 1.1), ("경기>과천시", 0.055, 0.07, 1.2),
    ("경기>하남시", 0.045, 0.065, 1.1), ("경기>화성시", 0.025, 0.055, 1.0),
    ("인천", 0.02, 0.05, 0.9), ("부산", 0.012, 0.04, 0.6), ("대구", 0.005, 0.05, 0.6),
]
n = len(dates)
common = []
level = 0.0
for i in range(n):
    # 2015~2021 상승, 2022~2023 하락, 이후 회복의 가상 사이클
    y = 2013 + i / 12
    cyc = 0.006 if y < 2021.8 else (-0.012 if y < 2023.5 else 0.004)
    common.append(cyc + random.gauss(0, 0.004))

out = {}
for name, mu, sig, beta in regions:
    lv, vals = 0.0, []
    for i in range(n):
        lv += beta * common[i] + (mu - 0.03) / 12 + random.gauss(0, sig / math.sqrt(12) * 0.5)
        vals.append(lv)
    # 2026-06 = 100 으로 재기준
    base = vals[dates.index("2026-06")]
    out[name] = [round(100 * math.exp(v - base), 2) for v in vals]

base_rate, mort = [], []
for d in dates:
    y = int(d[:4]) + (int(d[5:]) - 1) / 12
    br = 2.5 if y < 2014.6 else 2.0 if y < 2015.2 else 1.5 if y < 2016.5 else 1.25 if y < 2017.9 else \
         1.5 if y < 2019.6 else 1.0 if y < 2020.2 else 0.5 if y < 2021.6 else 1.25 if y < 2022.2 else \
         2.25 if y < 2022.8 else 3.25 if y < 2023.1 else 3.5 if y < 2024.8 else 3.0 if y < 2025.3 else 2.5
    base_rate.append([d, br])
    mort.append([d, round(br + 1.45 + random.gauss(0, 0.08), 2)])

data = {
    "sample": True,
    "updated": "샘플(가상) 데이터",
    "rone": {"source": "가상 샘플", "table": "A_2024_00045 (월) 매매가격지수_아파트 형식 모방",
             "item": "매매가격지수", "dates": dates, "regions": out, "sample": True},
    "ecos": {"source": "가상 샘플", "sample": True, "series": {
        "mortgage_rate": {"label": "예금은행 주택담보대출 금리(신규취급액, 연%)", "code": "121Y006/BECBLA0302", "points": mort},
        "base_rate": {"label": "한국은행 기준금리(연%)", "code": "722Y001/0101000", "points": base_rate}}},
}
with open(os.path.join(ROOT, "data", "data.json"), "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
print("sample written", len(dates), "months", len(out), "regions")
