from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
HOSPITAL_FILE = DATA / "hira_university_hospitals.csv"
REGISTRY_FILE = DATA / "university_hospitals.csv"

st.set_page_config(page_title="국내 대학병원 의료자원 분석", page_icon="🏥", layout="wide")
st.markdown("""
<style>
.main {background:#f5f8fc}
.block-container {padding-top:1.6rem;padding-bottom:2.5rem}
h1,h2,h3 {color:#17365d}
div[data-testid="stMetric"] {background:white;border:1px solid #e3eaf3;padding:14px;border-radius:12px}
</style>
""", unsafe_allow_html=True)

st.title("🏥 국내 대학병원 지역별 의료자원 분석")
st.caption("HIRA 의료기관 현황 + KOSIS 지역 인구 | 실제 수집자료 기반")

with st.sidebar:
    st.header("분석 설정")
    hospital_upload = st.file_uploader("병원 데이터 CSV (선택)", type="csv", key="hosp")
    population_upload = st.file_uploader("KOSIS 지역별 인구 CSV (선택)", type="csv", key="pop")
    st.caption("병원 목록은 연구자가 검수한 대학병원 레지스트리를 기준으로 합니다.")

if hospital_upload:
    hospitals = pd.read_csv(hospital_upload, dtype=str).fillna("")
elif HOSPITAL_FILE.exists():
    hospitals = pd.read_csv(HOSPITAL_FILE, dtype=str).fillna("")
else:
    hospitals = pd.read_csv(REGISTRY_FILE, dtype=str).fillna("")
    st.warning("HIRA 수집 데이터가 아직 없습니다. 먼저 API 키를 설정하고 scripts/collect_hira.py를 실행하세요.")

if "region" not in hospitals.columns:
    hospitals["region"] = "미분류"
if "hospital_name" not in hospitals.columns:
    hospitals["hospital_name"] = hospitals.get("hira_hospital_name", pd.Series(dtype=str))
hospitals["region"] = hospitals["region"].replace("", "미분류")
hospitals["hira_match"] = hospitals.get("hira_match", pd.Series(["레지스트리"] * len(hospitals))).fillna("")

st.markdown("### 핵심 현황")
a, b, c, d = st.columns(4)
a.metric("등록 대학병원", f"{hospitals['hospital_name'].nunique():,}개")
b.metric("HIRA 매칭", f"{(hospitals['hira_match'].str.contains('자동매칭', na=False)).sum():,}개")
c.metric("분석 지역", f"{hospitals['region'].nunique():,}개")
d.metric("수집 자료", "실측 CSV" if HOSPITAL_FILE.exists() or hospital_upload else "레지스트리")

st.divider()
left, right = st.columns(2)
with left:
    st.subheader("지역별 대학병원 분포")
    region_counts = hospitals.groupby("region", as_index=False)["hospital_name"].nunique().rename(columns={"hospital_name":"hospital_count"})
    fig = px.bar(region_counts.sort_values("hospital_count", ascending=False), x="region", y="hospital_count",
                 labels={"region":"지역권","hospital_count":"대학병원 수"}, text="hospital_count")
    fig.update_layout(height=380, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("병원별 목록")
    display_cols = [c for c in ["hospital_name","university","region","city","classification","hira_match","hira_address"] if c in hospitals.columns]
    st.dataframe(hospitals[display_cols], use_container_width=True, hide_index=True, height=380)

if {"latitude", "longitude"}.issubset(hospitals.columns):
    map_data = hospitals.copy()
    map_data["latitude"] = pd.to_numeric(map_data["latitude"], errors="coerce")
    map_data["longitude"] = pd.to_numeric(map_data["longitude"], errors="coerce")
    map_data = map_data.dropna(subset=["latitude", "longitude"])
    if not map_data.empty:
        st.subheader("대학병원 위치 분포")
        map_fig = px.scatter_geo(
            map_data, lat="latitude", lon="longitude", color="region",
            hover_name="hospital_name",
            hover_data=[c for c in ["university", "city", "hira_type"] if c in map_data.columns],
            projection="mercator"
        )
        map_fig.update_geos(fitbounds="locations", visible=True)
        map_fig.update_layout(height=520, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(map_fig, use_container_width=True)

st.divider()
st.subheader("수도권·비수도권 비교")
metro = {"수도권"}
hospitals["area_group"] = hospitals["region"].apply(lambda x: "수도권" if x in metro else ("미분류" if x == "미분류" else "비수도권"))
area_counts = hospitals.groupby("area_group", as_index=False)["hospital_name"].nunique().rename(columns={"hospital_name":"hospital_count"})
fig_area = px.pie(area_counts, names="area_group", values="hospital_count", hole=0.48)
fig_area.update_layout(height=350)
st.plotly_chart(fig_area, use_container_width=True)

st.divider()
st.subheader("병원별 상세 의료자원")
detail_file = DATA / "hira_university_hospital_details.csv"
if detail_file.exists():
    details = pd.read_csv(detail_file, dtype=str).fillna("")
    numeric_candidates = []
    for col in details.columns:
        if col in ("hospital_name", "hira_hospital_name", "collected_at", "source"):
            continue
        values = pd.to_numeric(details[col].astype(str).str.replace(",", ""), errors="coerce")
        if values.notna().sum() > 0:
            details[col] = values
            numeric_candidates.append(col)
    if numeric_candidates:
        selected_detail = st.selectbox("상세 API 수치 항목", numeric_candidates)
        detail_view = details[["hospital_name", selected_detail]].copy()
        detail_view = detail_view.dropna(subset=[selected_detail])
        st.dataframe(detail_view.sort_values(selected_detail, ascending=False), use_container_width=True, hide_index=True)
        st.caption("상세 API의 필드명은 HIRA 원 응답을 따릅니다. 항목의 의미와 단위를 확인한 후 해석하세요.")
    else:
        st.info("상세 API에서 수치형 항목이 확인되지 않았습니다. 원자료 CSV를 확인해 주세요.")
    st.download_button("병원별 상세 의료자원 CSV 다운로드", details.to_csv(index=False).encode("utf-8-sig"),
                       "hira_university_hospital_details.csv", "text/csv")
else:
    st.info("상세 API 수집 후 병상·간호등급·전문의·의료장비 등 병원별 상세 항목을 이 영역에서 확인할 수 있습니다.")

st.divider()
st.subheader("인구 대비 의료자원 분석")
if population_upload:
    population = pd.read_csv(population_upload)
    st.caption("KOSIS 파일의 지역·인구수 컬럼을 선택해 병원 분포와 결합합니다.")
    p1, p2 = st.columns(2)
    with p1:
        region_col = st.selectbox("인구 데이터의 지역 컬럼", population.columns)
    with p2:
        pop_candidates = [c for c in population.columns if "인구" in str(c) or "population" in str(c).lower()]
        pop_col = st.selectbox("인구수 컬럼", population.columns, index=population.columns.get_loc(pop_candidates[0]) if pop_candidates else 0)
    population[region_col] = population[region_col].astype(str).str.strip()
    population[pop_col] = pd.to_numeric(population[pop_col].astype(str).str.replace(",",""), errors="coerce")
    pop = population[[region_col,pop_col]].rename(columns={region_col:"city",pop_col:"population"})
    city_counts = hospitals.groupby("city", as_index=False)["hospital_name"].nunique().rename(columns={"hospital_name":"university_hospitals"})
    merged = city_counts.merge(pop, on="city", how="left")
    merged["hospitals_per_100k"] = merged["university_hospitals"] / merged["population"] * 100000
    st.dataframe(merged.sort_values("hospitals_per_100k", ascending=False), use_container_width=True, hide_index=True)
    chart = px.bar(merged.dropna(subset=["hospitals_per_100k"]).sort_values("hospitals_per_100k", ascending=False),
                   x="city", y="hospitals_per_100k", labels={"city":"시군구","hospitals_per_100k":"인구 10만 명당 대학병원 수"})
    st.plotly_chart(chart, use_container_width=True)
else:
    st.info("KOSIS에서 시군구별 주민등록인구 CSV를 내려받아 업로드하면 인구 10만 명당 대학병원 수를 계산합니다.")

st.divider()
st.subheader("데이터 품질 및 다운로드")
if "hira_match" in hospitals.columns:
    unmatched = hospitals[hospitals["hira_match"].str.contains("미매칭", na=False)]
    st.write(f"HIRA 미매칭 대상: {len(unmatched)}개 — 병원명 표기 차이를 확인해 레지스트리를 수정하세요.")
st.download_button("현재 병원 데이터 CSV 다운로드", hospitals.to_csv(index=False).encode("utf-8-sig"),
                   "korean_university_hospitals.csv", "text/csv")
st.markdown("**출처:** [HIRA 병원정보서비스](https://www.data.go.kr/data/15001698/openapi.do) · [HIRA 의료기관별상세정보](https://www.data.go.kr/data/15001699/openapi.do) · [KOSIS 주민등록인구](https://kosis.kr/)")
st.caption("주의: 대학병원 목록은 연구용 대상기관 레지스트리입니다. HIRA 자동매칭은 이름 기반 1차 결과이므로 공식 홈페이지와 주소를 대조해 검수해야 합니다. 현재 버전은 병원 분포 분석 중심이며 병상·간호사 수의 병원별 상세 수치는 별도 상세 API 연동 후 추가해야 합니다.")
