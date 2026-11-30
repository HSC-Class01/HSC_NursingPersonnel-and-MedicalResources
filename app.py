import io
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="국가별 간호인력 및 의료자원 비교",
    page_icon="🏥",
    layout="wide",
)

st.markdown("""
<style>
    .main {background: #f5f8fc;}
    .block-container {padding-top: 2rem; padding-bottom: 3rem;}
    h1, h2, h3 {color: #17365d;}
    div[data-testid="stMetric"] {
        background: white; border: 1px solid #e3eaf3;
        padding: 16px; border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)

st.title("🏥 국가별 간호인력 및 의료자원 현황 비교 분석")
st.caption("OECD · WHO 등 국제 통계자료 기반 | CSV 업로드형 분석 대시보드")

with st.sidebar:
    st.header("데이터 설정")
    uploaded = st.file_uploader("국가별 통계 CSV 업로드", type=["csv"])
    st.markdown("---")
    st.markdown("**필수 열**")
    st.code("country\nyear")
    st.markdown("**선택 지표 열**")
    st.code(
        "nurses_per_1000\n"
        "physicians_per_1000\n"
        "hospital_beds_per_1000\n"
        "life_expectancy\n"
        "health_spending_pct_gdp\n"
        "source"
    )
    st.caption("자료가 업로드되기 전에는 실제 통계값을 표시하지 않습니다.")

if uploaded is None:
    st.info("왼쪽 메뉴에서 분석할 CSV 파일을 업로드해 주세요.")
    st.subheader("대시보드에서 확인할 수 있는 항목")
    c1, c2, c3 = st.columns(3)
    c1.metric("간호인력", "CSV 업로드 후 표시")
    c2.metric("의료인력", "CSV 업로드 후 표시")
    c3.metric("의료자원", "CSV 업로드 후 표시")
    st.markdown("""
    ### 분석 안내
    1. OECD 또는 WHO 등에서 내려받은 국가별 통계 CSV를 준비합니다.
    2. CSV에 국가명(country)과 기준연도(year)를 포함합니다.
    3. 파일을 업로드하면 국가·연도별 지표 비교와 그래프가 표시됩니다.
    """)
    st.stop()

try:
    df = pd.read_csv(uploaded)
except Exception as exc:
    st.error(f"CSV 파일을 읽지 못했습니다: {exc}")
    st.stop()

required = {"country", "year"}
missing = required - set(df.columns)
if missing:
    st.error("필수 열이 없습니다: " + ", ".join(sorted(missing)))
    st.stop()

df["country"] = df["country"].astype(str).str.strip()
df["year"] = pd.to_numeric(df["year"], errors="coerce")
df = df.dropna(subset=["country", "year"]).copy()
df["year"] = df["year"].astype(int)

metrics = {
    "nurses_per_1000": ("간호인력 (인구 1,000명당)", "명"),
    "physicians_per_1000": ("의사 (인구 1,000명당)", "명"),
    "hospital_beds_per_1000": ("병상 (인구 1,000명당)", "개"),
    "life_expectancy": ("기대수명", "년"),
    "health_spending_pct_gdp": ("GDP 대비 경상의료비", "%"),
}
available = [key for key in metrics if key in df.columns]
for key in available:
    df[key] = pd.to_numeric(df[key], errors="coerce")

if not available:
    st.error("분석 가능한 지표 열이 없습니다. README의 CSV 형식을 확인해 주세요.")
    st.stop()

countries = sorted(df["country"].dropna().unique().tolist())
years = sorted(df["year"].dropna().unique().tolist())

f1, f2 = st.columns(2)
with f1:
    selected_countries = st.multiselect("비교할 국가", countries, default=countries[:min(5, len(countries))])
with f2:
    selected_year = st.selectbox("기준연도", years, index=len(years) - 1)

filtered = df[
    df["country"].isin(selected_countries) &
    (df["year"] == selected_year)
].copy()

st.markdown("### 핵심 지표")
metric_cols = st.columns(min(4, len(available)))
for i, key in enumerate(available[:4]):
    values = filtered[key].dropna()
    value = f"{values.mean():,.2f}" if not values.empty else "자료 없음"
    metric_cols[i].metric(metrics[key][0], value)

st.markdown("---")
st.markdown("### 국가별 지표 비교")

for key in available:
    chart_data = filtered.dropna(subset=[key])
    with st.container(border=True):
        st.subheader(metrics[key][0])
        if chart_data.empty:
            st.info("선택한 국가와 연도에 해당 지표가 없습니다.")
            continue
        fig = px.bar(
            chart_data.sort_values(key, ascending=False),
            x="country",
            y=key,
            text_auto=".2f",
            labels={"country": "국가", key: f"{metrics[key][0]} ({metrics[key][1]})"},
            color="country",
        )
        fig.update_layout(
            showlegend=False,
            height=360,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis_title="국가",
            yaxis_title=f"{metrics[key][0]} ({metrics[key][1]})",
        )
        st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.markdown("### 원자료 및 출처")
display_cols = ["country", "year"] + available
if "source" in df.columns:
    display_cols.append("source")
st.dataframe(
    filtered[display_cols].sort_values(["country", "year"]),
    use_container_width=True,
    hide_index=True,
)
csv_bytes = filtered.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    "분석 결과 CSV 다운로드",
    data=csv_bytes,
    file_name=f"healthcare_comparison_{selected_year}.csv",
    mime="text/csv",
)
if "source" in filtered.columns:
    sources = sorted(filtered["source"].dropna().astype(str).unique())
    st.write("사용된 출처:", ", ".join(sources) if sources else "출처 열에 기재된 값 없음")
else:
    st.warning("CSV에 source 열이 없어 출처를 확인할 수 없습니다. 결과를 공유하기 전에 출처를 기록해 주세요.")

st.caption("주의: 국가별 지표의 정의와 기준연도가 다를 수 있으므로 원자료의 메타데이터를 확인한 뒤 해석하세요.")
