# 국내 대학병원 지역별 의료자원 불균형 분석

기존 OECD 국가별 비교 대시보드와 분리된 국내 대학병원 분석 프로젝트입니다.

## 분석 범위
- 대학병원 목록 및 소재 지역
- 상급종합병원·종합병원 구분
- 지역별 대학병원 수와 분포
- 인구 데이터 결합 및 인구 10만 명당 의료기관 수
- HIRA 원자료 CSV 다운로드 및 출처·수집일 기록

> 주의: HIRA 병원정보서비스는 의료기관 기본정보를 제공하며, 대학병원 여부를 별도 종별로 제공하지 않습니다. 따라서 `data/university_hospitals.csv`는 연구자가 검토·관리하는 대상기관 목록입니다. 병원명 매칭 결과는 반드시 검수해야 합니다. HIRA 요양기호는 암호화된 값이며 복호화할 수 없습니다.

## 데이터 출처
- HIRA 병원정보서비스: https://www.data.go.kr/data/15001698/openapi.do
- HIRA 의료기관별상세정보서비스: https://www.data.go.kr/data/15001699/openapi.do
- KOSIS 주민등록인구(시군구별·연령별): https://kosis.kr/statisticsList/mass/mass_list.jsp?org_id=101&tbl_id=DT_1B04006
- KOSIS Open API: https://kosis.kr/openapi/

## 설치 및 실행
```bash
pip install -r korea_university_hospitals/requirements.txt
streamlit run korea_university_hospitals/app.py
```

## HIRA 데이터 수집
공공데이터포털에서 HIRA 병원정보서비스 활용 신청 후 발급받은 일반 인증키를 환경변수로 등록합니다.

Windows PowerShell:
```powershell
$env:DATA_GO_KR_SERVICE_KEY="발급받은_인증키"
python korea_university_hospitals/scripts/collect_hira.py
```

macOS/Linux:
```bash
export DATA_GO_KR_SERVICE_KEY="발급받은_인증키"
python korea_university_hospitals/scripts/collect_hira.py
```

수집 결과는 `data/hira_university_hospitals.csv`에 저장됩니다. API 키는 코드나 저장소에 절대 커밋하지 마세요.

## 인구 데이터
KOSIS의 시군구별·연령별 주민등록인구 통계를 CSV로 내려받아 대시보드 사이드바에서 업로드할 수 있습니다. 컬럼은 최소한 `지역`, `인구수`를 포함해야 합니다. 원본 파일의 컬럼명이 다르면 대시보드에서 컬럼을 선택합니다.

## GitHub Actions 자동 갱신
Repository Settings → Secrets and variables → Actions에 `DATA_GO_KR_SERVICE_KEY`를 등록하면 매월 1일(UTC 00:20) HIRA 병원 목록 수집 작업이 실행됩니다. GitHub Actions는 수집 CSV가 변경된 경우에만 커밋합니다.

## 현재 데이터의 한계
- 대학병원 목록은 공식적인 단일 법정 분류가 아니므로 연구 대상 목록을 명시적으로 정의해야 합니다.
- HIRA 기본정보 API의 주소·기관 종별·좌표를 우선 수집합니다. 병상·인력 등 상세 항목은 별도 상세 API의 제공 항목과 기관별 응답을 확인한 뒤 추가해야 합니다.
- 현재 대시보드는 실제 수집된 CSV만 표시하며, 자료가 없을 때 임의의 통계값을 생성하지 않습니다.
- 병원별 의료자원 수와 지역별 전체 의료자원 통계는 집계 단위가 다를 수 있어 단순 합산하지 않습니다.

## 저장소 구성
```text
korea_university_hospitals/
├── app.py
├── requirements.txt
├── README.md
├── data/
│   └── university_hospitals.csv
└── scripts/
    └── collect_hira.py
.github/workflows/
└── monthly-hira-refresh.yml
```
