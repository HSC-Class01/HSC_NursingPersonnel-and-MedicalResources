"""Collect HIRA hospital basic information and match a curated university-hospital registry."""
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
BASE_URL = "https://apis.data.go.kr/B551182/hospInfoServicev2/getHospBasisList"


def normalize(value):
    return "".join(str(value or "").lower().split()).replace("(의)", "")


def parse_items(xml_text):
    root = ET.fromstring(xml_text)
    result_code = root.findtext(".//resultCode")
    result_msg = root.findtext(".//resultMsg")
    if result_code not in (None, "00"):
        raise RuntimeError(f"HIRA API error {result_code}: {result_msg}")
    return [{child.tag: child.text for child in item} for item in root.findall(".//items/item")]


def main():
    service_key = os.getenv("DATA_GO_KR_SERVICE_KEY")
    if not service_key:
        raise SystemExit("DATA_GO_KR_SERVICE_KEY 환경변수를 설정하세요. 키를 코드에 직접 입력하지 마세요.")
    if not REGISTRY.exists():
        raise SystemExit(f"대상 병원 목록 파일이 없습니다: {REGISTRY}")

    registry = pd.read_csv(REGISTRY, dtype=str).fillna("")
    names = registry["hospital_name"].tolist()
    collected = []

    # HIRA 종별 코드: 01 상급종합병원, 11 종합병원
    for class_code in ("01", "11"):
        page = 1
        while True:
            params = {
                "ServiceKey": service_key,
                "pageNo": page,
                "numOfRows": 500,
                "clCd": class_code,
            }
            response = requests.get(BASE_URL, params=params, timeout=60)
            response.raise_for_status()
            items = parse_items(response.text)
            if not items:
                break
            collected.extend(items)
            total_text = ET.fromstring(response.text).findtext(".//totalCount")
            total = int(total_text or 0)
            if page * 500 >= total:
                break
            page += 1
            time.sleep(0.15)

    hira = pd.DataFrame(collected).fillna("")
    if hira.empty:
        raise SystemExit("HIRA 응답에 병원 데이터가 없습니다. API 키와 요청량을 확인하세요.")

    # HIRA 병원명과 연구 대상 목록을 정규화해 일치시킵니다.
    name_col = next((c for c in ("yadmNm", "요양기관명", "병원명") if c in hira.columns), None)
    if not name_col:
        raise SystemExit(f"병원명 필드를 찾지 못했습니다. 반환 필드: {list(hira.columns)}")
    hira["_match_name"] = hira[name_col].map(normalize)
    registry["_match_name"] = registry["hospital_name"].map(normalize)

    matched = []
    for _, target in registry.iterrows():
        candidates = hira[hira["_match_name"].apply(
            lambda name: name == target["_match_name"]
            or (len(target["_match_name"]) >= 5 and target["_match_name"] in name)
        )]
        if candidates.empty:
            matched.append({**target.drop(labels=["_match_name"]).to_dict(),
                            "hira_match": "미매칭"})
            continue
        for _, source in candidates.iterrows():
            row = target.drop(labels=["_match_name"]).to_dict()
            row.update({
                "hira_match": "이름 기준 자동매칭-검수 필요",
                "hira_hospital_name": source.get(name_col, ""),
                "hira_type": source.get("clCdNm", source.get("종별코드명", "")),
                "hira_address": source.get("addr", source.get("주소", "")),
                "hira_phone": source.get("telno", source.get("전화번호", "")),
                "hira_ykiho_encrypted": source.get("ykiho", ""),
                "latitude": source.get("YPos", source.get("yPos", "")),
                "longitude": source.get("XPos", source.get("xPos", "")),
                "collected_at": pd.Timestamp.now(tz="Asia/Seoul").isoformat(),
                "source": "건강보험심사평가원 병원정보서비스",
            })
            matched.append(row)

    result = pd.DataFrame(matched)
    DATA.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    hira.drop(columns=["_match_name"], errors="ignore").to_csv(
        DATA / "hira_general_and_tertiary_hospitals_raw.csv",
        index=False, encoding="utf-8-sig"
    )
    print(f"대상 목록 {len(registry)}개, 매칭 결과 {len(result)}개")
    print(f"저장: {OUTPUT}")


if __name__ == "__main__":
    main()
