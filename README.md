# 국가별 간호인력 및 의료자원 현황 비교 분석

OECD·WHO 등 공신력 있는 국제 통계자료를 활용해 국가별 간호인력과 의료자원 현황을 비교·분석하는 Streamlit 대시보드 프로젝트입니다.

## 주요 기능

- 국가 및 연도별 의료자원 데이터 CSV 업로드
- 인구 1,000명당 간호사 수·의사 수·병상 수 비교
- 국가별 지표를 막대그래프와 비교표로 시각화
- 선택한 국가의 지표 추이 확인
- 분석에 사용한 원자료 CSV 다운로드
- 데이터 출처와 기준연도 확인

> 이 프로젝트는 업로드한 통계를 분석합니다. 자료가 업로드되기 전에는 실제 국가별 순위나 수치를 임의로 생성하지 않습니다. 국가 간 비교 시에는 지표 정의와 기준연도가 일치하는지 확인해야 합니다.

## 데이터 출처

- [OECD Health Statistics](https://www.oecd.org/en/data/datasets/oecd-health-statistics.html)
- [OECD Data Explorer](https://data-explorer.oecd.org/)
- [WHO Global Health Observatory](https://www.who.int/data/gho)
- [Our World in Data](https://ourworldindata.org/)

## 데이터 형식

CSV 파일에는 아래 열을 포함해 주세요.

| 열 이름 | 설명 | 필수 여부 |
|---|---|---|
| country | 국가명 | 필수 |
| year | 기준연도 | 필수 |
| nurses_per_1000 | 인구 1,000명당 간호인력 | 선택 |
| physicians_per_1000 | 인구 1,000명당 의사 | 선택 |
| hospital_beds_per_1000 | 인구 1,000명당 병상 | 선택 |
| life_expectancy | 기대수명(년) | 선택 |
| health_spending_pct_gdp | GDP 대비 경상의료비(%) | 선택 |
| source | 데이터 출처 | 선택 |

지표 열은 숫자로 입력하고, 결측값은 빈칸으로 두면 됩니다.

## 실행 방법

```bash
pip install -r requirements.txt
streamlit run app.py
```

실행 후 브라우저에서 Streamlit이 안내하는 로컬 주소를 열고 CSV 파일을 업로드하세요.

## 저장소 구성

```text
.
├── .gitignore
├── README.md
├── app.py
└── requirements.txt
```

## 분석 시 유의사항

- 국가별 통계는 조사 시점, 간호인력의 정의, 병상 분류 등 산출 기준이 다를 수 있습니다.
- 가장 최근 자료라고 해서 모든 국가의 기준연도가 같지는 않을 수 있습니다.
- 출처와 기준연도를 확인한 뒤 비교 결과를 해석해야 합니다.

## 국내 대학병원 지역별 의료자원 분석

국내 대학병원 목록, HIRA 의료기관 기본·상세정보, 지역별 인구를 결합하는 별도 분석 프로젝트를 추가했습니다.

- 프로젝트 안내: [korea_university_hospitals/README.md](korea_university_hospitals/README.md)
- Streamlit 대시보드: [korea_university_hospitals/app.py](korea_university_hospitals/app.py)
- HIRA 수집 스크립트: [korea_university_hospitals/scripts/collect_hira.py](korea_university_hospitals/scripts/collect_hira.py)
- 월간 갱신 Workflow: [.github/workflows/monthly-hira-refresh.yml](.github/workflows/monthly-hira-refresh.yml)

HIRA API 사용을 위해 GitHub Actions Secret `DATA_GO_KR_SERVICE_KEY` 등록이 필요합니다. 대학병원 대상 목록은 연구자가 검수·수정해야 하는 레지스트리로 관리합니다.
