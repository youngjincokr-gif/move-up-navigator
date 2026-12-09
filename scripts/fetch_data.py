"""
갈아타기 시뮬레이터 - 데이터 수집 스크립트
------------------------------------------------
1) 한국부동산원 R-ONE  : (월) 매매가격지수_아파트 (STATBL_ID=A_2024_00045), 전 지역
2) 한국은행 ECOS       : 예금은행 주택담보대출 금리(신규취급액, 121Y006 / BECBLA0302)
                         한국은행 기준금리(722Y001 / 0101000)

결과는 data/data.json 하나로 저장되고, index.html이 이 파일을 읽습니다.
API 키는 환경변수로 받습니다 (GitHub 저장소 Settings > Secrets 에 등록).
    RONE_API_KEY, ECOS_API_KEY

키가 없거나 호출이 실패하면 기존 data.json의 해당 부분을 그대로 둡니다.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "data.json")
KST = timezone(timedelta(hours=9))

RONE_URL = "https://www.reb.or.kr/r-one/openapi/SttsApiTblData.do"
RONE_STATBL_ID = "A_2024_00045"      # (월) 매매가격지수_아파트
RONE_START = "201301"                # 수집 시작월 (YYYYMM)

ECOS_URL = "https://ecos.bok.or.kr/api/StatisticSearch"
ECOS_SERIES = {
    # key: (통계표코드, 주기, 항목코드, 표시명)
    "mortgage_rate": ("121Y006", "M", "BECBLA0302", "예금은행 주택담보대출 금리(신규취급액, 연%)"),
    "base_rate": ("722Y001", "M", "0101000", "한국은행 기준금리(연%)"),
}
ECOS_START = "201301"


def log(*a):
    print("[fetch]", *a, flush=True)


def get_json(url, params=None, tries=3):
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=60)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # 네트워크 일시 오류 재시도
            last = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"요청 실패: {url} ({last})")


# ---------------------------------------------------------------- R-ONE
def fetch_rone(key):
    rows, page, total = [], 1, None
    while True:
        params = {
            "KEY": key, "Type": "json", "pIndex": page, "pSize": 1000,
            "STATBL_ID": RONE_STATBL_ID, "DTACYCLE_CD": "MM",
            "START_WRTTIME": RONE_START,
        }
        j = get_json(RONE_URL, params)
        if "SttsApiTblData" not in j:
            raise RuntimeError(f"R-ONE 응답 오류: {json.dumps(j, ensure_ascii=False)[:300]}")
        block = j["SttsApiTblData"]
        head = block[0]["head"]
        if total is None:
            total = int(head[0]["list_total_count"])
            log(f"R-ONE 전체 {total}건")
        part = block[1]["row"] if len(block) > 1 else []
        rows.extend(part)
        if page == 1 or page % 5 == 0:
            log(f"R-ONE {page}페이지 · 누적 {len(rows)}/{total}건 (이번 페이지 {len(part)}건)")
        if not part or len(rows) >= total:
            break
        page += 1
        time.sleep(0.3)
    return rows


def build_rone(rows):
    # 같은 통계표 안에 여러 항목이 있으면 '지수' 항목만 사용
    items = {}
    for r in rows:
        items.setdefault(r.get("ITM_NM", ""), 0)
        items[r.get("ITM_NM", "")] += 1
    idx_items = [k for k in items if "지수" in k and "변동" not in k] or list(items)
    use_item = max(idx_items, key=lambda k: items[k])
    log("사용 항목:", use_item, "| 전체 항목:", items)

    series, dates = {}, set()
    for r in rows:
        if r.get("ITM_NM", "") != use_item:
            continue
        t = str(r.get("WRTTIME_IDTFR_ID") or r.get("WRTTIME_DESC") or "")
        t = "".join(ch for ch in t if ch.isdigit())[:6]
        if len(t) != 6:
            continue
        d = f"{t[:4]}-{t[4:]}"
        try:
            v = float(r["DTA_VAL"])
        except (TypeError, ValueError, KeyError):
            continue
        name = (r.get("CLS_FULLNM") or r.get("CLS_NM") or "").strip()
        if not name:
            continue
        series.setdefault(name, {})[d] = v
        dates.add(d)

    dates = sorted(dates)
    regions = {}
    for name, m in series.items():
        vals = [m.get(d) for d in dates]
        if sum(v is not None for v in vals) >= 24:  # 2년 미만 시계열은 제외
            regions[name] = vals
    log(f"R-ONE 지역 {len(regions)}개, {dates[0]} ~ {dates[-1]}")
    return {
        "source": "한국부동산원 R-ONE 부동산통계정보 Open API",
        "table": f"{RONE_STATBL_ID} (월) 매매가격지수_아파트",
        "item": use_item,
        "dates": dates,
        "regions": dict(sorted(regions.items())),
    }


# ---------------------------------------------------------------- ECOS
def fetch_ecos(key):
    end = datetime.now(KST).strftime("%Y%m")
    out = {}
    for k, (code, cyc, item, label) in ECOS_SERIES.items():
        url = f"{ECOS_URL}/{key}/json/kr/1/1000/{code}/{cyc}/{ECOS_START}/{end}/{item}"
        j = get_json(url)
        if "StatisticSearch" not in j:
            raise RuntimeError(f"ECOS 응답 오류({code}): {json.dumps(j, ensure_ascii=False)[:300]}")
        pts = []
        for r in j["StatisticSearch"]["row"]:
            t = r["TIME"]
            try:
                pts.append([f"{t[:4]}-{t[4:6]}", float(r["DATA_VALUE"])])
            except (TypeError, ValueError):
                continue
        out[k] = {"label": label, "code": f"{code}/{item}", "points": pts}
        log(f"ECOS {k}: {len(pts)}개, 최신 {pts[-1] if pts else '-'}")
    return {"source": "한국은행 경제통계시스템 ECOS Open API", "series": out}


# ---------------------------------------------------------------- main
def main():
    data = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)

    rone_key = os.environ.get("RONE_API_KEY", "").strip()
    ecos_key = os.environ.get("ECOS_API_KEY", "").strip()
    changed = False

    if rone_key:
        try:
            data["rone"] = build_rone(fetch_rone(rone_key))
            changed = True
        except Exception as e:
            log("R-ONE 실패 - 기존 데이터 유지:", e)
    else:
        log("RONE_API_KEY 없음 - R-ONE 건너뜀")

    if ecos_key:
        try:
            data["ecos"] = fetch_ecos(ecos_key)
            changed = True
        except Exception as e:
            log("ECOS 실패 - 기존 데이터 유지:", e)
    else:
        log("ECOS_API_KEY 없음 - ECOS 건너뜀")

    if not changed:
        log("갱신된 데이터 없음")
        return 0

    # 두 소스가 모두 실제 데이터면 샘플 표시 해제
    data["sample"] = not (rone_key and ecos_key and "rone" in data and "ecos" in data
                          and not data.get("rone", {}).get("sample")
                          and not data.get("ecos", {}).get("sample"))
    data["updated"] = datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    log("저장 완료:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
