"""
Beyond Access — 기술은 왜 인간에게 적응을 요구하는가?
2025 디지털정보격차 실태조사(NIA)로 본 '접근 이후의 격차'

실행: python -m streamlit run app.py
구조(11주차와 같음): 자료 읽기 → 사이드바 위젯 → 고른 행만 남긴 표(view) → 숫자·차트·표
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# ── 0. 페이지 설정 ─────────────────────────────────────────────
# [수업 밖] st.set_page_config: 브라우저 탭 제목과 넓은 화면 배치를 정합니다. 맨 위에 한 번만 씁니다.
st.set_page_config(page_title="Beyond Access", layout="wide")

# 색의 뜻을 한곳에서 정하고 모든 차트에 같은 색을 씁니다(10주차 color_discrete_map).
SECTOR_COLORS = {"접근": "#0E9AA7", "역량": "#E8833A", "활용": "#7A8B99"}  # 청록=접근, 주황=역량
GROUP_COLORS = {"일반국민": "#2F3B48", "4대 계층 평균": "#9AA5B1", "장애인": "#5B5FC7",
                "고령층": "#C2477F", "저소득층": "#2E8B57", "농어민": "#A0782C"}
GROUPS4 = ["장애인", "고령층", "저소득층", "농어민"]
FONT = "Pretendard, 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif"
SOURCE = "출처: 과학기술정보통신부·NIA, 「2025 디지털정보격차 실태조사 보고서」(2026.3)"


def tidy(fig, y_title, height=420):
    """모든 차트에 같은 글꼴·배경·범례 위치를 적용합니다(10주차 update_layout)."""
    fig.update_layout(template="simple_white", font_family=FONT, height=height,
                      yaxis_title=y_title, legend_title_text="",
                      legend=dict(orientation="h", y=1.08, x=0),
                      margin=dict(l=10, r=10, t=40, b=10))
    return fig


# ── 1. 자료 읽기 (11주차 2-1, 12주차 1-3) ───────────────────────
HERE = Path(__file__).parent


@st.cache_data
def load_data():
    return pd.read_csv(HERE / "data" / "digital_divide_2025.csv")


data = load_data()

# ── 2. 사이드바 위젯 (11주차 2-2) ───────────────────────────────
st.sidebar.header("조건 고르기")

st.sidebar.subheader("① ② 연도별 추이")
years = st.sidebar.slider("기간", 2021, 2025, (2021, 2025))
measure = st.sidebar.selectbox("지표 종류", ["상대 수준 (일반국민 = 100)", "원점수 (100점 만점)"])
sector = st.sidebar.selectbox("계층별 비교에 쓸 부문", ["역량", "접근", "활용"])

st.sidebar.subheader("②~⑤ 비교할 계층")
groups = st.sidebar.multiselect("계층", GROUPS4 + ["4대 계층 평균"], default=GROUPS4)

st.sidebar.subheader("③ 과업별 이용 능력")
device = st.sidebar.selectbox("기기", ["모바일", "PC"])

st.sidebar.subheader("④ 고령층 안의 차이")
split = st.sidebar.selectbox("나누는 기준", ["연령", "월가구소득", "성별"])

# 화면의 이름을 CSV의 값으로 바꿉니다(11주차 2-2의 metric 사전과 같은 방식).
dataset = {"상대 수준 (일반국민 = 100)": "상대수준", "원점수 (100점 만점)": "원점수"}[measure]
unit = {"상대수준": "일반국민 = 100", "원점수": "점 (100점 만점)"}[dataset]

# ── 3. 필터: 고른 행만 남긴 표 view (11주차 2-3) ────────────────
if not groups:
    st.warning("비교할 계층을 하나 이상 고르세요.")
    st.stop()

in_years = data["year"].between(years[0], years[1])
trend = data[(data["dataset"] == dataset) & in_years & data["sector"].isin(["접근", "역량", "활용"])]
avg_view = trend[trend["group"] == "4대 계층 평균"]                   # ① 차트용
group_list = groups + (["일반국민"] if dataset == "원점수" else [])   # 원점수에는 일반국민 점수가 있음
group_view = trend[(trend["sector"] == sector) & trend["group"].isin(group_list)]  # ② 차트용

# ── 머리말 ─────────────────────────────────────────────────────
st.title("Beyond Access")
st.markdown("#### 기술은 왜 인간에게 적응을 요구하는가?")
st.markdown("기기와 인터넷에 **접근**할 수 있게 된 뒤에도, 그것을 **쓸 수 있는 능력(역량)**의 격차는 남아 있을까요? "
            "공공 통계로 격차가 *어디서* 나타나는지 확인하고, 그 의미를 인지과학 연구로 해석합니다.")
st.caption("4대 정보취약계층: 장애인 · 고령층(만 55세 이상) · 저소득층(기초생활수급자) · 농어민. "
           "조사 대상 15,000명, 2025년 10~12월 대면 면접. " + SOURCE)

# ── 4. 핵심 수치 카드 (11주차 3-1) ──────────────────────────────
start_row = avg_view[avg_view["year"] == years[0]].set_index("sector")["value"]
end_row = avg_view[avg_view["year"] == years[1]].set_index("sector")["value"]
gap_end = end_row["접근"] - end_row["역량"]
gap_start = start_row["접근"] - start_row["역량"]

c1, c2, c3 = st.columns(3)
c1.metric(f"{years[1]}년 접근 (4대 계층 평균)", f"{end_row['접근']:.1f}",
          f"{end_row['접근'] - start_row['접근']:+.1f} ({years[0]}년 대비)")
c2.metric(f"{years[1]}년 역량 (4대 계층 평균)", f"{end_row['역량']:.1f}",
          f"{end_row['역량'] - start_row['역량']:+.1f} ({years[0]}년 대비)")
c3.metric("접근과 역량의 차이", f"{gap_end:.1f}점",
          f"{gap_end - gap_start:+.1f} ({years[0]}년 대비)", delta_color="off")
st.caption(f"단위: {unit}. 차이는 두 지표 사이의 점수 차이이며, '접근 가능한 사람 중 못 쓰는 사람의 비율'이 아닙니다.")

# ── ① 접근 vs 역량 (선 그래프, 10주차 2-2·4-2·4-3) ──────────────
st.divider()
st.subheader("① 기술에 접근할 수 있는가, 그리고 쓸 수 있는가?")

fig1 = px.line(avg_view.sort_values("year"), x="year", y="value", color="sector",
               symbol="sector", markers=True, color_discrete_map=SECTOR_COLORS,
               labels={"year": "연도", "value": unit, "sector": "부문"},
               category_orders={"sector": ["접근", "활용", "역량"]})
if dataset == "상대수준":
    fig1.add_hline(y=100, line_dash="dot", annotation_text="일반국민 = 100",
                   annotation_position="top left")
fig1.add_annotation(x=years[1], y=(end_row["접근"] + end_row["역량"]) / 2,
                    text=f"차이 {gap_end:.1f}점", showarrow=False, xshift=-45)
fig1.update_xaxes(dtick=1)
fig1.update_yaxes(range=[0, 105])
st.plotly_chart(tidy(fig1, unit), width="stretch")

change = gap_end - gap_start
if abs(change) < 1:
    change_text = "거의 변하지 않았습니다"
elif change < 0:
    change_text = f"{-change:.1f}점 줄었습니다"
else:
    change_text = f"{change:.1f}점 늘었습니다"
st.info(f"**읽는 법** · {years[0]}~{years[1]}년 4대 계층 평균의 접근은 {start_row['접근']:.1f} → {end_row['접근']:.1f}, "
        f"역량은 {start_row['역량']:.1f} → {end_row['역량']:.1f}입니다. "
        f"두 지표 사이의 차이는 {gap_start:.1f} → {gap_end:.1f}점으로 {change_text}.")
if dataset == "원점수":
    st.caption("원점수로 보면 일반국민도 접근(91.0점)에 비해 역량(65.4점)이 낮습니다(2025). "
               "다만 접근과 역량은 서로 다른 문항으로 잰 점수라, 두 점수의 차이는 참고로만 봅니다.")
    if "활용" in avg_view["sector"].values and years[0] <= 2024 < years[1]:
        st.caption("⚠ 활용 원점수는 2025년에 모든 집단에서 약 12점 뛰었습니다(일반국민 57.9 → 70.6). "
                   "보고서에 이유가 적혀 있지 않아, 2024→2025 활용 원점수 변화는 해석하지 않습니다.")

# ── ② 계층별 추이 (선 그래프) ───────────────────────────────────
st.divider()
st.subheader(f"② 계층마다 {sector} 수준은 어떻게 달라졌는가?")

fig2 = px.line(group_view.sort_values("year"), x="year", y="value", color="group",
               symbol="group", markers=True, color_discrete_map=GROUP_COLORS,
               labels={"year": "연도", "value": unit, "group": "계층"})
if dataset == "상대수준":
    fig2.add_hline(y=100, line_dash="dot", annotation_text="일반국민 = 100",
                   annotation_position="bottom left")
fig2.update_xaxes(dtick=1)
fig2.update_yaxes(range=[0, 105])
st.plotly_chart(tidy(fig2, unit), width="stretch")

last = group_view[group_view["year"] == years[1]].sort_values("value")
first = group_view[group_view["year"] == years[0]].sort_values("value")
low = last.iloc[0]
same_order = list(first["group"]) == list(last["group"])  # 처음과 끝 연도의 순위가 같은지
order_text = "처음 연도와 순위가 같습니다." if same_order else "처음 연도와 순위가 달라졌습니다."
st.info(f"**읽는 법** · {years[1]}년 {sector} 수준이 가장 낮은 계층은 **{low['group']}**({low['value']:.1f})이고, "
        f"계층 순위는 {years[0]}년과 비교해 {order_text}")

# ── ③ 과업별 이용 능력 (가로 막대, 10주차 3-2) ──────────────────
st.divider()
st.subheader(f"③ 어떤 일이 특히 어려운가? — {device} 이용 능력 7개 항목 (2025)")

ability = data[(data["dataset"] == "이용능력") & (data["sector"] == device)
               & data["group"].isin(["일반국민"] + groups) & (data["item"] != "7개 항목 평균")]
# [수업 밖] orientation="h": 항목 이름이 길어 막대를 가로로 눕힙니다. barmode="group": 계층 막대를 나란히 놓습니다.
# text_auto: 막대 끝에 값을 적어 색을 구분하기 어려워도 숫자로 읽을 수 있게 합니다.
fig3 = px.bar(ability, x="value", y="item", color="group", orientation="h", barmode="group",
              text_auto=".1f", color_discrete_map=GROUP_COLORS,
              category_orders={"group": ["일반국민"] + groups},
              labels={"value": "'할 수 있다' 응답 비율(%)", "item": "", "group": "계층"})
fig3.update_xaxes(range=[0, 100])
st.plotly_chart(tidy(fig3, "", height=560), width="stretch")

# 항목별로 '일반국민 − 계층' 차이를 계산해 가장 큰 항목과 가장 작은 항목을 찾습니다.
wide = ability.pivot_table(index="item", columns="group", values="value")
lines = []
for g in groups:
    gap = (wide["일반국민"] - wide[g]).sort_values()
    lines.append(f"- **{g}**: 차이가 가장 작은 일은 '{gap.index[0]}'({gap.iloc[0]:.1f}%p), "
                 f"가장 큰 일은 '{gap.index[-1]}'({gap.iloc[-1]:.1f}%p)")
st.info("**읽는 법** · 일반국민과의 차이(%p, 음수는 일반국민보다 높다는 뜻)\n" + "\n".join(lines))
st.caption("단위: 각 일을 '할 수 있다'(매우 그렇다 + 그런 편이다)고 답한 비율(자기보고). 보고서 표 7·8(p.31).")

# ── ④ 고령층 안의 차이 (묶은 막대) ──────────────────────────────
st.divider()
st.subheader(f"④ 나이만의 문제인가? — 고령층 안에서 {split}에 따른 차이 (2025)")

elder = data[(data["dataset"] == "고령층내부") & (data["item"].isin([split, "전체"]))
             & data["sector"].isin(["접근", "역량", "활용"])]
fig4 = px.bar(elder, x="group", y="value", color="sector", barmode="group", text_auto=".1f",
              color_discrete_map=SECTOR_COLORS,
              category_orders={"sector": ["접근", "활용", "역량"]},
              labels={"group": "", "value": "일반국민 = 100", "sector": "부문"})
fig4.add_hline(y=100, line_dash="dot", annotation_text="일반국민 = 100", annotation_position="top left")
st.plotly_chart(tidy(fig4, "일반국민 = 100", height=440), width="stretch")

comp = elder[(elder["sector"] == "역량") & (elder["item"] == split)]
acc = elder[(elder["sector"] == "접근") & (elder["item"] == split)]
st.info(f"**읽는 법** · {split}에 따라 고령층의 역량은 {comp['value'].min():.1f} ~ {comp['value'].max():.1f}로 "
        f"{comp['value'].max() - comp['value'].min():.1f}점 벌어집니다. 같은 기준으로 접근은 "
        f"{acc['value'].min():.1f} ~ {acc['value'].max():.1f}입니다. "
        "연령과 소득은 서로 겹쳐 있어(나이가 많을수록 소득이 낮은 경향), 이 표만으로 어느 쪽의 영향인지 나눌 수 없습니다.")
st.caption("고령층 = 만 55세 이상(일반국민 표본 중 2,300명). 보고서 제3-2장 표 1(p.84).")

# ── ⑤ AI 서비스: 왜 쓰지 않는가 (가로 막대) ──────────────────────
st.divider()
st.subheader("⑤ 새로운 기술(AI)에서도 같은 일이 반복되는가? (2025)")

ai_exp = data[data["dataset"] == "AI경험률"].set_index("group")["value"]
ai_learn = data[data["dataset"] == "AI역량"].set_index("group")["value"]
k1, k2, k3 = st.columns(3)
k1.metric("AI 서비스 경험률 · 일반국민", f"{ai_exp['일반국민']:.1f}%")
k2.metric("AI 서비스 경험률 · 4대 계층 평균", f"{ai_exp['4대 계층 평균']:.1f}%")
k3.metric("'새 AI를 배우는 게 어렵지 않다' · 일반국민", f"{ai_learn['일반국민']:.1f}%",
          f"4대 계층 평균 {ai_learn['4대 계층 평균']:.1f}%", delta_color="off")

reasons = data[(data["dataset"] == "AI비이용이유") & data["group"].isin(["일반국민"] + groups)]
fig5 = px.bar(reasons, x="value", y="item", color="group", orientation="h", barmode="group",
              text_auto=".1f", color_discrete_map=GROUP_COLORS,
              category_orders={"group": ["일반국민"] + groups},
              labels={"value": "응답 비율(%) · 복수응답", "item": "", "group": "계층"})
fig5.update_xaxes(range=[0, 75])
st.plotly_chart(tidy(fig5, "", height=600), width="stretch")

hard = reasons[reasons["item"] == "⑤ 이용방법이 어려워서"].set_index("group")["value"]
# 집단마다 가장 많이 고른 이유를 계산합니다(idxmax: 값이 가장 큰 행의 위치).
top = reasons.loc[reasons.groupby("group")["value"].idxmax()]
top_text = ", ".join(f"{r.group} '{r.item}'({r.value:.1f}%)" for r in top.itertuples())
st.info(f"**읽는 법** · 집단별로 가장 많이 고른 이유: {top_text}. "
        f"'⑤ 이용방법이 어려워서'는 일반국민 {hard['일반국민']:.1f}%" +
        "".join(f", {g} {hard[g]:.1f}%" for g in groups) +
        "로, 일반국민에게도 적지 않습니다.")
st.caption("대상: AI 서비스를 한 번도 써 본 적 없는 응답자. 해당 이유를 모두 고르는 복수응답이라 합이 100%를 넘습니다. "
           "단위는 실제 응답 비율(%)이며 ①~④의 '일반국민 = 100' 상대 수준과 다릅니다. 보고서 부록1 그림 1·3·7(p.293~299).")

# ── ⑥ 해석: 데이터 · 선행연구 · 가설을 나눠 적기 ────────────────
st.divider()
st.subheader("⑥ 어떻게 해석할 수 있는가?")
st.markdown("""
| 구분 | 내용 |
|---|---|
| **데이터로 확인한 것** | 접근은 일반국민 수준에 가깝지만(96.6) 역량은 65.9이고, 그 차이는 5년간 거의 줄지 않았습니다. 모바일에서는 '파일을 컴퓨터로 이동'의 차이가 가장 크고(고령층 29.3%p) '다른 사람에게 파일 전송'이 가장 작습니다(16.5%p). PC는 7개 항목 모두 차이가 30%p 안팎으로 큽니다. 고령층 안에서도 연령·소득·성별에 따라 역량이 크게 다릅니다. AI를 쓰지 않는 이유로 '이용방법이 어려워서'를 고른 비율은 일반국민도 37.5%입니다. |
| **선행연구에서 알려진 것** | 사람이 한 번에 머릿속에 붙잡아 둘 수 있는 정보는 많지 않습니다(작업기억의 한계). 낯설고 여러 단계로 된 화면은 이 부담을 키웁니다(인지 부하 이론). 나이 들면서 처리 속도는 평균적으로 느려지지만, 기술 사용은 교육·태도·자신감 같은 요인과 함께 설명되고, 새로운 것을 꾸준히 배우는 경험은 고령기에도 인지 기능과 관련이 있습니다. |
| **제안하는 해석(가설)** | 격차의 일부는 사람의 능력만이 아니라, 기술이 요구하는 **학습 비용과 인지 부담**에서 생길 수 있습니다. 이 데이터는 뇌 기능을 측정하지 않았으므로 원인을 증명하지 않습니다. 사용자 실험으로 검증할 가설입니다. |
""")
st.markdown("**기술이 사람에게 맞추는 설계 방향(제안)**: 이전 화면을 기억하지 않아도 되는 화면 · 한 번에 한 단계씩 안내 · "
            "익숙한 방식(메신저처럼)을 빌려 쓰기 · 업데이트 뒤에도 메뉴 위치 유지 · 되돌리기 쉬운 오류 처리 · "
            "사용자가 고르는 쉬운 모드. 이 대시보드도 같은 원칙(한 화면 한 질문, 같은 색 같은 뜻, 차트마다 읽는 법)으로 만들었습니다.")

# ── 7. 표와 내려받기 (11주차 4-1) ────────────────────────────────
st.divider()
st.subheader("데이터와 출처")
st.caption("아래 표는 ①·② 차트에 쓰인 현재 선택(기간·지표·부문·계층)입니다. 모든 행에 단위, 집계 기준, 보고서 표 번호와 쪽수를 적었습니다.")
table = pd.concat([avg_view, group_view]).drop_duplicates()
st.dataframe(table, hide_index=True, width="stretch")
st.download_button("현재 선택 CSV 저장", data=table.to_csv(index=False).encode("utf-8-sig"),
                   file_name="beyond_access_selected.csv", mime="text/csv")
st.download_button("전체 분석용 CSV 저장", data=data.to_csv(index=False).encode("utf-8-sig"),
                   file_name="digital_divide_2025.csv", mime="text/csv")
st.caption(SOURCE + " · https://www.nia.or.kr/site/nia_kor/ex/bbs/View.do?bcIdx=29168&cbIdx=81623&parentSeq=29168")
