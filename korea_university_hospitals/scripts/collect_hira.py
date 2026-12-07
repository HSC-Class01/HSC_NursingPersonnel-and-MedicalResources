"""Collect HIRA hospital basic and selected detailed resources for a curated university-hospital registry."""
import json
import os
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REGISTRY = DATA / "university_hospitals.csv"
OUTPUT = DATA / "hira_university_hospitals.csv"
DETAIL_OUTPUT = DATA / "hira_university_hospital_details.csv"
RAW_OUTPUT = DATA / "hira_university_hospital_details_raw.json"
BASE_URL = "https://apis.data.go.kr/B551182/hospInfoServicev2/getHospBasisList"
DETAIL_BASE = "https://apis.data.go.kr/B551182/MadmDtlInfoService2.8"


def normalize(value):
    return "".join(str(value or "").lower().split()).replace("(의)", "")


def parse_xml_items(xml_text):
    root = ET.fromstring(xml_text)
    code = root.findtext(".//resultCode")
    message = root.findtext(".//resultMsg")
    if code not in (None, "00"):
        raise RuntimeError(f"HIRA API error {code}: {message}")
    return [{child.tag: child.text for child in item} for item in root.findall(".//items/item")]


def parse_detail_items(response):
    response.raise_for_status()
    try:
        payload = response.json()
        body = payload.get("response", {}).get("body", {})
        items = body.get("items", {}).get("item", [])
        if isinstance(items, dict):
            items = [items]
        if isinstance(items, list):
            return items
        return []
    except (ValueError, AttributeError):
        return parse_xml_items(response.text)


def main():
    service_key = os.getenv("DATA_GO_KR_SERVICE_KEY")
    if not service_key:
        raise SystemExit("DATA_GO_KR_SERVICE_KEY 환경변수를 설정하세요. 키를 코드에 직접 입력하지 마세요.")
    if not REGISTRY.exists():
        raise SystemExit(f"대상 병원 목록 파일이 없습니다: {REGISTRY}")

    registry = pd.read_csv(REGISTRY, dtype=str).fillna("")
    collected = []

    # HIRA 종별 코드: 01 상급종합병원, 11 종합병원
    for class_code in ("01", "11"):
        page = 1
        while True:
            params = {"ServiceKey": service_key, "pageNo": page, "numOfRows": 500, "clCd": class_code}
            response = requests.get(BASE_URL, params=params, timeout=60)
            response.raise_for_status()
            items = parse_xml_items(response.text)
            if not items:
                break
            collected.extend(items)
            total = int(ET.fromstring(response.text).findtext(".//totalCount") or 0)
            if page * 500 >= total:
                break
            page += 1
            time.sleep(0.15)

    hira = pd.DataFrame(collected).fillna("")
    if hira.empty:
        raise SystemExit("HIRA 응답에 병원 데이터가 없습니다. API 키와 요청량을 확인하세요.")

    name_col = next((c for c in ("yadmNm", "요양기관명", "병원명") if c in hira.columns), None)
    if not name_col:
        raise SystemExit(f"병원명 필드를 찾지 못했습니다. 반환 필드: {list(hira.columns)}")
    hira["_match_name"] = hira[name_col].map(normalize)
    registry["_match_name"] = registry["hospital_name"].map(normalize)

    matched_rows, detail_rows, raw_details = [], [], []
    detail_endpoints = {
        "facility": "getEqpInfo2.8",
        "hospital_detail": "getDtlInfo2.8",
        "nursing_grade": "getNursigGrdInfo2.8",
        "specialist_by_department": "getSpcSbjtSdrInfo2.8",
        "medical_equipment": "getMedOftInfo2.8",
        "other_staff": "getEtcHstInfo2.8",
    }

    for _, target in registry.iterrows():
        key = target["_match_name"]
        candidates = hira[hira["_match_name"].apply(
            lambda name: name == key or (len(key) >= 5 and key in name)
        )]
        if candidates.empty:
            matched_rows.append({**target.drop(labels=["_match_name"]).to_dict(), "hira_match": "미매칭"})
            continue

        for _, source in candidates.iterrows():
            base = target.drop(labels=["_match_name"]).to_dict()
            base.update({
                "hira_match": "이름 기준 자동매칭-검수 필요",
                "hira_hospital_name": source.get(name_col, ""),
                "hira_type": source.get("clCdNm", ""),
                "hira_address": source.get("addr", ""),
                "hira_phone": source.get("telno", ""),
                "hira_ykiho_encrypted": source.get("ykiho", ""),
                "latitude": source.get("YPos", source.get("yPos", "")),
                "longitude": source.get("XPos", source.get("xPos", "")),
                "collected_at": pd.Timestamp.now(tz="Asia/Seoul").isoformat(),
                "source": "건강보험심사평가원 병원정보서비스",
            })
            matched_rows.append(base)

            detail_flat = {"hospital_name": base["hospital_name"], "hira_hospital_name": base["hira_hospital_name"]}
            ykiho = source.get("ykiho", "")
            if ykiho:
                for prefix, endpoint in detail_endpoints.items():
                    url = f"{DETAIL_BASE}/{endpoint}"
                    try:
                        res = requests.get(url, params={
                            "serviceKey": service_key, "ykiho": ykiho,
                            "pageNo": 1, "numOfRows": 100, "_type": "json"
                        }, timeout=45)
                        items = parse_detail_items(res)
                        raw_details.append({
                            "hospital_name": base["hospital_name"],
                            "endpoint": endpoint,
                            "response": items,
                        })
                        # Keep all returned fields; endpoint prefixes prevent column collisions.
                        for idx, item in enumerate(items):
                            if isinstance(item, dict):
                                for field, value in item.items():
                                    if isinstance(value, (dict, list)):
                                        value = json.dumps(value, ensure_ascii=False)
                                    suffix = f"_{idx+1}" if len(items) > 1 else ""
                                    detail_flat[f"{prefix}_{field}{suffix}"] = value
                    except Exception as exc:
                        detail_flat[f"{prefix}_error"] = str(exc)[:250]
                    time.sleep(0.12)
            detail_flat["collected_at"] = pd.Timestamp.now(tz="Asia/Seoul").isoformat()
            detail_flat["source"] = "건강보험심사평가원 의료기관별상세정보서비스"
            detail_rows.append(detail_flat)

    DATA.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(matched_rows).to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    pd.DataFrame(detail_rows).to_csv(DETAIL_OUTPUT, index=False, encoding="utf-8-sig")
    RAW_OUTPUT.write_text(json.dumps(raw_details, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"등록 대상 {len(registry)}개 / HIRA 기본정보 매칭 {sum(r.get('hira_match','').startswith('이름 기준') for r in matched_rows)}개")
    print(f"기본정보: {OUTPUT}")
    print(f"상세정보: {DETAIL_OUTPUT}")


if __name__ == "__main__":
    main()
