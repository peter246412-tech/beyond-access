"""
BEYOND ACCESS — 기술은 왜 인간에게 적응을 요구하는가?
접근 이후에 남는 격차: 공공데이터로 본 디지털·AI 이용 장벽

연구 질문: 디지털 기술의 이용 역량 격차는 어떤 사용자 집단과 과업에서 나타나며,
          이러한 결과는 인간 중심 기술 설계에 어떤 시사점을 제공하는가?
자료: 과학기술정보통신부·NIA 「2025 디지털정보격차 실태조사 보고서」(2026.3, 국가승인통계 제120017호)
실행: python -m streamlit run app.py

분석 틀 = HCI 연구 절차
  STEP 01 문제 발견 → 02 사용자 분석 → 03 과업 분석 → 04 사용자 다양성 → 05 인간–AI 상호작용
  → 06 설계 시사점(설계 의사결정 지원) → 07 후속 검증
모든 STEP의 설명은 Observed Evidence(관찰) / HCI Interpretation(해석) / Design Hypothesis(가설)로 나눕니다.

코드 구조(11주차와 같음): 자료 읽기 → 위젯 → 고른 행만 남긴 표 → 숫자·차트·표
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import planner as P              # STEP 06 UX 리서치 플래너의 계산(CSV 값 → 조사 계획)
import research_rules as R       # 플래너의 규칙·문장 틀(dict)
from design_guide import TASK_TYPES  # 연구자 정의 과업 분류(계산 없음)

# ── 0. 페이지 설정과 공통 상수 ───────────────────────────────────
# [수업 밖] st.set_page_config: 브라우저 탭 제목·아이콘·넓은 화면 배치. 맨 위에 한 번만 씁니다.
st.set_page_config(page_title="Beyond Access", page_icon=":material/accessibility_new:",
                   layout="wide")
# [수업 밖] 화면 모양(CSS)은 .streamlit/style.css 한 파일에 모아 두고 여기서 한 줄로 읽어 옵니다.
# st.html에 CSS 파일 경로(Path)를 주면 Streamlit이 <style>로 감싸 넣고, 화면 공간은 차지하지 않습니다.
st.html(Path(__file__).parent / ".streamlit" / "style.css")

# 색의 뜻을 한곳에서 정하고 모든 차트에서 같은 뜻으로 씁니다(10주차 color_discrete_map).
# 세 색은 dataviz 검증 스크립트(validate_palette.js)로 색각이상에서도 구분되는지 확인한 값입니다.
COLORS = {"접근": "#008C82", "활용": "#4C5FD5", "역량": "#D9622B"}  # 청록·블루·주황
GAP_TEXT = "#B4561A"     # '격차' 글씨(주황보다 진하게 해서 흰 배경에서도 잘 읽히게)
BASE = "#8B95A3"         # 일반국민(비교 기준) = 회색 (흰 배경 대비 3.03:1, 그래픽 기준 3:1 통과)
FOCUS = "#1B2A41"        # 지금 비교하는 계층 = 네이비
OTHER = "#D3D9E0"        # 그 밖의 계층 = 옅은 회색
NAVY, MUTED, GRID = "#1B2A41", "#6B7785", "#EDF0F3"
GROUP_COLORS = {"고령층": "#B5466B", "농어민": "#9A7A2E", "장애인": "#5B5FC7",
                "저소득층": "#3C8D5A", "4대 계층 평균": "#1B2A41"}
GROUPS4 = ["장애인", "고령층", "저소득층", "농어민"]   # 보고서 표의 순서
GROUP_OPTIONS = GROUPS4 + ["4대 계층 평균"]
SECTORS = ["접근", "활용", "역량"]
HARD = "⑤ 이용방법이 어려워서"
KNOW = "② 아직 AI에 대해 잘 몰라서"
FONT = "Pretendard, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif"
SOURCE = "출처: 과학기술정보통신부·NIA, 「2025 디지털정보격차 실태조사 보고서」(2026.3)"
REPORT_URL = "https://www.nia.or.kr/site/nia_kor/ex/bbs/View.do?bcIdx=29168&cbIdx=81623&parentSeq=29168"
# [수업 밖] 범례 클릭으로 선·막대를 숨기지 못하게 합니다(itemclick=False). 핵심 비교 대상이 사라지는 것을 막습니다.
LEGEND = dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text="",
              itemclick=False, itemdoubleclick=False)


# ── 공통 함수: 차트 모양, 기준선, STEP 머리, 근거 상자 ───────────
def style(fig, y_title="", x_title="", height=420, legend=False, right=8):
    """모든 차트에 같은 글꼴·여백·격자를 적용합니다(10주차 update_layout)."""
    fig.update_layout(template="simple_white", height=height,
                      font=dict(family=FONT, size=14, color=NAVY),
                      paper_bgcolor="white", plot_bgcolor="white",
                      xaxis_title=x_title, yaxis_title=y_title,
                      margin=dict(l=8, r=right, t=40 if legend else 16, b=8),
                      showlegend=legend, legend=LEGEND,
                      hoverlabel=dict(font_family=FONT, bgcolor="white"),
                      # [수업 밖] dataviz 규격: 막대 끝을 4px 둥글게, 막대 사이에 간격을 두어 두께를 줄임
                      barcornerradius=4, bargap=0.3, bargroupgap=0.06)
    fig.update_xaxes(ticks="", linecolor="#C9D0D8", title_font_color=MUTED)
    fig.update_yaxes(ticks="", linecolor="#C9D0D8", gridcolor=GRID, showgrid=True,
                     title_font_color=MUTED)
    return fig


def show(fig):
    # [수업 밖] theme=None: 위에서 정한 색과 글꼴을 그대로 씁니다.
    # config: 차트 위 도구 막대를 숨겨 화면을 단순하게 합니다(확대·저장 기능은 쓰지 않음).
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False}, width="stretch")


def ref_line(fig, y, text, color=MUTED, dash="dot"):
    """기준선(add_hline)을 긋고, 이름은 차트 오른쪽 바깥에 적어 막대·숫자와 겹치지 않게 합니다."""
    fig.add_hline(y=y, line_dash=dash, line_color=color, line_width=1.5)
    fig.add_annotation(x=1, xref="paper", y=y, text=text, showarrow=False, xanchor="left",
                       xshift=6, align="left", font=dict(color=color, size=12))


def md(text):
    """Markdown에서 물결표(~) 두 개가 취소선이 되는 것을 막습니다(예: '55~59세')."""
    return text.replace("~", "\\~")


STEP_NAMES = {"01": "문제 발견", "02": "사용자 분석", "03": "과업 분석", "04": "사용자 다양성",
              "05": "인간–AI 상호작용", "06": "UX 리서치 플래너", "07": "후속 검증"}


def step_intro(no, title, anchor, message, scope, badge=""):
    """STEP 머리: 큰 번호 → 질문(제목) → 단계 이름·자료 범위 → 한 줄 핵심 메시지. 모든 STEP을 같은 모양으로 씁니다.
    badge를 주면 번호 옆에 표시합니다(STEP 06 '핵심 기능')."""
    st.space("large")
    # [수업 밖] 번호는 실제 분석 순서라 크게 씁니다. 모양은 style.css 6번의 'ba-step-no'.
    tag = f'<span class="ba-step-badge">{badge}</span>' if badge else ""
    st.html(f'<p class="ba-step-no">{no}{tag}</p>')
    st.header(title, anchor=anchor)
    st.caption(f"{STEP_NAMES[no]}, {scope}")
    st.markdown(f"#### {message}")


def evidence(no, observed, interpretation, hypothesis, decision, verify):
    """근거 상자. 화면에는 '관찰한 사실'과 '이 결과로 정할 수 있는 것'만 보이고,
    이론 해석·설계 가설·한계는 펼쳐보기 하나에 넣습니다(내용은 그대로, 위치만 접음).
    칸 위쪽 선 모양으로 근거의 종류를 구분합니다: 실선 = 관찰, 점선 = 해석, 파선 = 가설(style.css 7번)."""
    # [수업 밖] container(key=...)를 주면 Streamlit이 'st-key-…' 이름표를 붙여, CSS가 이 칸만 꾸밀 수 있습니다.
    with st.container(key=f"ev-obs-{no}"):
        st.markdown(f"**관찰한 사실** :gray[조사 데이터에서 확인한 내용]\n\n{md(observed)}")
    # key를 준 container에 style.css 8번의 청록 강조 상자 모양을 입힙니다.
    with st.container(key=f"decision-{no}"):
        st.markdown(f":material/check_circle: **이 결과로 정할 수 있는 것**  \n{decision}")
    with st.expander("해석·가설·한계 보기", icon=":material/menu_book:"):
        e2, e3 = st.columns(2, gap="large")
        with e2.container(key=f"ev-int-{no}"):
            st.markdown(f"**이론 해석** :gray[이론에 근거한 해석 가능성]\n\n{interpretation}")
        with e3.container(key=f"ev-hyp-{no}"):
            st.markdown(f"**설계 가설** :gray[검증이 필요한 가설]\n\n{hypothesis}")
        st.caption(f"한계: {verify}")


def hero_gauge(acc, comp, year):
    """첫 화면 그림: 0~100 눈금 위에 역량(주황)과 접근(청록)을 찍고, 두 점 사이 간격(차이)을 괄호로 표시합니다.
    숫자는 CSV에서 계산한 값이고, 점의 가로 위치는 값 그대로 백분율(left: 96.6%)로 정합니다. 모양은 style.css 5번."""
    gap = acc - comp
    ticks = "".join(f'<span class="ba-tick" style="left:{t}%">{t}</span>' for t in range(0, 101, 10))
    return f"""
<figure class="ba-gauge" role="img"
  aria-label="{year}년 일반국민을 100으로 둘 때 4대 정보취약계층의 접근 수준 {acc:.1f}, 다루는 능력(역량) 수준 {comp:.1f}, 두 지표의 차이 {gap:.1f}점">
  <p class="ba-gauge-title">{year}년, 일반국민을 100으로 둘 때 4대 정보취약계층의 수준</p>
  <div class="ba-scale">
    <div class="ba-track"></div>
    {ticks}
    <div class="ba-label" style="left:{comp:.1f}%">다루는 능력(역량)<b>{comp:.1f}</b></div>
    <div class="ba-label" style="left:{acc:.1f}%">접근<b>{acc:.1f}</b></div>
    <div class="ba-dot ba-dot--comp" style="left:{comp:.1f}%"></div>
    <div class="ba-dot ba-dot--acc" style="left:{acc:.1f}%"></div>
    <div class="ba-gap" style="left:{comp:.1f}%; width:{gap:.1f}%"></div>
    <div class="ba-gap-text" style="left:{(acc + comp) / 2:.1f}%">두 지표의 차이 {gap:.1f}점</div>
  </div>
  <p class="ba-gauge-note">두 상대 지표 사이의 점수 차이이며, '접근할 수 있는 사람 중 못 쓰는 사람의 비율'이 아닙니다.</p>
</figure>"""


PRIORITY_NOTE = ("격차의 크기는 **무엇을 먼저 조사할지** 정하는 참고 근거입니다. 실제 개선 우선순위는 "
                 "서비스와의 관련성, 이용 빈도, 실패했을 때의 위험도(예: 금융·의료 업무)를 함께 고려해 정해야 합니다.")


def change_phrase(d):
    """변화량을 말로 바꿉니다. 0.5점 미만은 '거의 변하지 않음'으로 씁니다."""
    if abs(d) < 0.5:
        return "거의 변하지 않았습니다"
    return f"{abs(d):.1f}점 {'줄었' if d < 0 else '늘었'}습니다"


def gap_label(g):
    """일반국민 − 계층 차이를 글로 씁니다. 음수면 계층이 더 높다는 뜻입니다."""
    return f"격차 {g:.1f}%p" if g >= 0 else f"{-g:.1f}%p 높음"


# ── 1. 자료 읽기 (11주차 2-1, 12주차 1-3) ───────────────────────
HERE = Path(__file__).parent


@st.cache_data
def load_data():
    return pd.read_csv(HERE / "data" / "digital_divide_2025.csv")


data = load_data()
rel = data[data["dataset"] == "상대수준"]          # 일반국민 = 100 기준 상대 수준
ability = data[data["dataset"] == "이용능력"]      # PC·모바일 7개 과업
elder_all = data[data["dataset"] == "고령층내부"]  # 고령층 안의 연령·소득·성별
ai_exp = data[data["dataset"] == "AI경험률"].set_index("group")["value"]
ai_learn = data[data["dataset"] == "AI역량"].set_index("group")["value"]
reasons_wide = data[data["dataset"] == "AI비이용이유"].pivot_table(index="item", columns="group", values="value")
comp25 = rel[(rel["year"] == 2025) & (rel["sector"] == "역량")].set_index("group")["value"]
mob = ability[ability["sector"] == "모바일"].pivot_table(index="item", columns="group", values="value")
mob_gap_elder = (mob["일반국민"] - mob["고령층"]).drop("7개 항목 평균").sort_values()
inc = elder_all[(elder_all["item"] == "월가구소득") & (elder_all["sector"] == "역량")].set_index("group")["value"]

# ── 2. 사이드바: 목차와 전역 조건 하나 (11주차 2-2) ─────────────
with st.sidebar:
    st.markdown("**BEYOND ACCESS**")
    st.caption("기술은 왜 인간에게 적응을 요구하는가?")
    years = st.slider("분석 기간", 2021, 2025, (2021, 2025), key="years",
                      help="5년 추이 자료가 있는 부분에만 적용됩니다.")
    st.caption(":material/info: 첫 화면의 핵심 수치와 STEP 01·02에 적용됩니다. "
               "STEP 03 이후는 2025년 한 해 자료입니다.")
    st.markdown("**목차**")
    st.markdown("[STEP 01 문제 발견](#step1)  \n"
                "[STEP 02 사용자 분석](#step2)  \n"
                "[STEP 03 과업 분석](#step3) :orange-badge[핵심]  \n"
                "[STEP 04 사용자 다양성](#step4)  \n"
                "[STEP 05 인간–AI 상호작용](#step5) :orange-badge[핵심]  \n"
                "[STEP 06 UX 리서치 플래너](#step6) :blue-badge[핵심 기능]  \n"
                "[STEP 07 후속 검증](#step7)  \n"
                "[데이터와 출처](#data)")
    st.caption("각 차트의 조건은 차트 바로 위에서 바꿀 수 있습니다.")

start, end = years

# ── 3. 첫 화면: 연구 질문 · 핵심 수치 · 한눈에 보기 · 사용자 ─────
avg = rel[rel["group"] == "4대 계층 평균"].pivot_table(index="year", columns="sector", values="value")
s_row, e_row = avg.loc[start], avg.loc[end]
gap_s = s_row["접근"] - s_row["역량"]
gap_e = e_row["접근"] - e_row["역량"]

# 히어로: 정체성 문구·바로가기·제목·부제·눈금을 하나의 네이비 판으로 묶습니다(모양은 style.css 12-1).
with st.container(key="hero"):
    # 이 도구가 무엇인지 다섯 질문에 한 문장씩 답합니다(2열 배치, 좁은 화면에서는 1열. 모양은 style.css 13번).
    ABOUT = [("누가 쓰나", "UX 리서처가 씁니다."),
             ("언제 쓰나", "사용자 조사 초기 단계에 씁니다."),
             ("어떤 문제를 푸나", "조사 대상·과업의 근거 찾는 시간을 줄입니다."),
             ("보고서와 다른 점", "집단·서비스를 고르면 조사 계획이 됩니다."),
             ("무엇을 얻나", "조사 계획서 초안(.md)을 내려받습니다.")]
    about = "".join(f"<div><dt>{q}</dt><dd>{a}</dd></div>" for q, a in ABOUT)
    st.html('<div class="ba-identity"><p class="ba-identity-title">공공데이터 기반 UX 리서치 계획 도구'
            '<a class="ba-cta" href="#step6">조사 계획 만들기 → STEP 06</a></p>'
            f'<dl class="ba-about">{about}</dl></div>')
    st.title("기술은 왜 인간에게 적응을 요구하는가?", anchor=False)
    st.markdown("### :gray[접근 이후에 남는 격차: 공공데이터로 본 디지털·AI 이용 장벽]")
    # 첫 화면의 핵심 그림: 접근과 다루는 능력(역량) 사이의 간격을 0~100 눈금 위에 보여 줍니다(숫자는 CSV에서 계산).
    st.html(hero_gauge(e_row["접근"], e_row["역량"], end))

# [수업 밖] st.container(horizontal=True): 숫자를 가로로 놓고, 화면이 좁으면 다음 줄로 넘깁니다(숫자 잘림 방지).
with st.container(horizontal=True):
    st.metric(f"접근 · {end}", f"{e_row['접근']:.1f}", f"{e_row['접근'] - s_row['접근']:+.1f}",
              width=180,
              help="기기 보유·인터넷 상시 접속. 4대 정보취약계층 평균, 일반국민 = 100 기준")
    st.metric(f"다루는 능력(역량) · {end}", f"{e_row['역량']:.1f}", f"{e_row['역량'] - s_row['역량']:+.1f}",
              width=180,
              help="PC·모바일 기기를 다루는 능력. 4대 정보취약계층 평균, 일반국민 = 100 기준")
    st.metric("차이 (접근 − 역량)", f"{gap_e:.1f}점", f"{gap_e - gap_s:+.1f}",
              delta_color="off", width=180,
              help="두 지표 사이의 점수 차이입니다. '접근할 수 있는 사람 중 못 쓰는 사람의 비율'이 아닙니다.")

# 누가, 무엇을 위해 쓰는가: 핵심 사용자 1명 + 보조 사용자 3명(사용 예시이며 조사 데이터가 아님)
st.subheader("누가 이 도구로 무엇을 정하는가", anchor="users")
PERSONAS = [  # (구분, 역할, 목적, 얻는 결과, 관련 STEP)
    ("핵심 사용자", "UX 리서처", "누구를 모집하고 어떤 과업으로 조사할지 정한다",
     "근거 데이터·모집 조건·테스트 과업·인터뷰 질문·설계 가설을 담은 조사 계획서 초안", "STEP 06 (근거: STEP 02–05)"),
    ("보조 사용자", "UX/UI 디자이너", "어떤 화면·과업부터 살펴볼지 정한다",
     "격차가 큰 과업과 연결된 설계 가설", "STEP 03 · 06"),
    ("보조 사용자", "IT·AI 서비스 기획자", "새 서비스(AI 등)의 이용 장벽을 파악한다",
     "집단별 AI 미이용 이유와 장벽 종류", "STEP 05 · 06"),
    ("보조 사용자", "디지털 포용 정책 담당자", "교육·지원 대상을 정할 참고 자료를 찾는다",
     "집단·과업별 격차와 집단 안의 차이", "STEP 02 · 04"),
]
for col, (kind, role, goal, gets, where) in zip(st.columns([1.5, 1, 1, 1], gap="medium"), PERSONAS):
    # height="stretch": 같은 줄의 카드가 가장 긴 카드 높이에 맞춰 늘어나 아래 끝이 가지런해집니다.
    core = "core" if kind == "핵심 사용자" else "sub"
    with col.container(key=f"persona-{core}-{role}", height="stretch"):
        st.caption(kind)
        st.markdown(f"**{role}**")
        st.markdown(f":gray[목적] {goal}")
        st.markdown(f":gray[얻는 결과] {gets}")
        st.caption(where)
st.html('<a class="ba-cta ba-cta--block" href="#step6">조사 계획 만들기 → STEP 06 UX 리서치 플래너</a>')
st.caption("카드는 사용 예시이며 조사 데이터가 아닙니다.")

# 조사 정보와 읽는 법: 연구 질문·핵심 발견·조사 설명·한눈에 보기 표·읽는 법을 펼쳐보기 하나에 모읍니다(내용은 그대로).
low4 = comp25[GROUPS4].idxmin()
with st.expander("조사 정보와 읽는 법", icon=":material/info:"):
    st.markdown("> **연구 질문** · 디지털 기술의 이용 역량 격차는 어떤 사용자 집단과 과업에서 나타나며, "
                "이러한 결과는 인간 중심 기술 설계에 어떤 시사점을 제공하는가?")
    st.markdown(
        f"**핵심 발견** {end}년 4대 정보취약계층의 접근 수준은 일반국민의 **{e_row['접근']:.1f}%** 수준이지만, "
        f"다루는 능력(역량)은 **{e_row['역량']:.1f}%** 수준에 머뭅니다. 두 지표의 차이는 "
        f":orange[**{gap_e:.1f}점**]으로, {start}년({gap_s:.1f}점)과 비교해 {change_phrase(gap_e - gap_s)}.")
    st.caption(f"숫자 아래 작은 숫자는 {start}년 대비 변화 · 단위: 일반국민 = 100 기준 · "
               "4대 정보취약계층 = 장애인, 고령층(만 55세 이상), 저소득층(기초생활수급자), 농어민 · "
               "조사 대상 15,000명, 2025년 10–12월 대면 면접 · " + SOURCE)
    st.markdown("##### 한눈에 보기")
    st.markdown(md(f"""
| 질문 | 답 | 근거 |
|---|---|---|
| 왜 분석하는가? | 접근({e_row['접근']:.1f})은 일반국민에 가깝지만 다루는 능력(역량, {e_row['역량']:.1f})은 낮습니다. 접근할 수 있다고 쓸 수 있는 것은 아닙니다. | [STEP 01](#step1) |
| 누구에게 나타나는가? | 역량이 가장 낮은 계층은 {low4}({comp25[low4]:.1f})이고, 고령층 안에서도 소득에 따라 {inc.min():.1f}–{inc.max():.1f}로 다릅니다. | [STEP 02](#step2) · [04](#step4) |
| 어떤 과업에서? | 모바일에서 고령층의 격차는 '{mob_gap_elder.index[-1]}' {mob_gap_elder.iloc[-1]:.1f}%p, '{mob_gap_elder.index[0]}' {mob_gap_elder.iloc[0]:.1f}%p입니다. AI 경험률은 고령층 {ai_exp['고령층']:.1f}%, 일반국민 {ai_exp['일반국민']:.1f}%입니다. | [STEP 03](#step3) · [05](#step5) |
| 어떻게 설계할까? | 기억보다 인식, 익숙한 정신 모형 활용, 단계 안내와 오류 복구 (검증이 필요한 가설) | [STEP 06](#step6) |
| 누가 무엇을 정하나? | UX 리서처가 조사 대상, 테스트 과업, 인터뷰 질문, 설계 가설을 정하는 출발점(디자이너·기획자도 참고) | [STEP 06](#step6) · [07](#step7) |
"""))
    st.info("각 STEP은 **관찰한 사실**(조사 데이터에서 확인한 내용)을 먼저 보여 주고, **이론 해석**(이론에 근거한 해석 가능성)과 "
            "**설계 가설**(검증이 필요한 가설)은 '해석·가설·한계 보기'에 담았습니다. NIA 조사는 작업기억이나 인지 부하를 "
            "직접 측정하지 않았으므로, 해석과 가설은 원인을 증명하지 않습니다.", icon=":material/rule:")

# ── STEP 01. 문제 발견 (선 그래프, 10주차 2-2·4-2·4-3) ──────────
step_intro("01", "접근할 수 있다는 것", "step1",
           "접근은 일반국민에 가까워졌지만, 다루는 능력(역량)과의 차이는 그대로입니다.",
           f"{start}–{end}년 추이")

# [수업 밖] st.segmented_control: 선택지가 2~3개일 때 모든 선택지를 한눈에 보여 줍니다.
# selectbox와 같은 역할이며, required=True라 선택이 비는 일이 없습니다.
measure = st.segmented_control("지표 종류", ["일반국민 = 100 기준", "원점수 (100점 만점)"],
                               default="일반국민 = 100 기준", required=True, key="measure")
ds1 = "상대수준" if measure.startswith("일반국민") else "원점수"   # CSV의 dataset 이름은 그대로
unit1 = "일반국민 = 100" if ds1 == "상대수준" else "점 (100점 만점)"
s1 = data[(data["dataset"] == ds1) & (data["group"] == "4대 계층 평균")
          & data["sector"].isin(SECTORS) & data["year"].between(start, end)].sort_values("year")
v1 = s1[s1["year"] == end].set_index("sector")["value"]   # 마지막 연도 값
v0 = s1[s1["year"] == start].set_index("sector")["value"]  # 첫 연도 값

fig1 = px.line(s1, x="year", y="value", color="sector", markers=True,
               color_discrete_map=COLORS, category_orders={"sector": SECTORS},
               labels={"year": "연도", "value": unit1, "sector": "부문"})
fig1.update_traces(line_width=2, marker_size=9)   # dataviz: 선 2px, 점 8px 이상
if ds1 == "상대수준":
    fig1.add_hline(y=100, line_dash="dot", line_color=MUTED,
                   annotation_text="일반국민 = 100", annotation_position="top left",
                   annotation_font_color=MUTED)
# 범례 대신 선 끝에 이름과 값을 바로 적습니다(색을 기억하지 않아도 읽히게).
for sec in SECTORS:
    # 글자는 본문색(대비 확보), 부문의 색은 글자 앞 ● 표시와 선이 맡습니다.
    fig1.add_annotation(x=end, y=v1[sec], showarrow=False, xanchor="left", xshift=12,
                        text=f"<span style='color:{COLORS[sec]}'>●</span> <b>{sec}</b> {v1[sec]:.1f}",
                        font=dict(color=NAVY, size=15))
# 접근과 역량 사이를 양쪽 화살표로 잇고 차이를 적습니다(10주차 add_annotation).
gap1 = v1["접근"] - v1["역량"]
fig1.add_annotation(x=end, y=v1["접근"], ax=end, ay=v1["역량"], axref="x", ayref="y",
                    text="", showarrow=True, arrowhead=2, arrowside="end+start",
                    arrowwidth=2, arrowcolor=GAP_TEXT, xshift=-30)
fig1.add_annotation(x=end, y=(v1["활용"] + v1["역량"]) / 2, text=f"<b>차이 {gap1:.1f}점</b>",
                    showarrow=False, xanchor="right", xshift=-40, font=dict(color=GAP_TEXT, size=16))
fig1.update_xaxes(dtick=1, tickformat="d", range=[start - 0.2, end + 0.45])
fig1.update_yaxes(range=[0, 108 if ds1 == "상대수준" else 100])
st.caption(f"현재 보는 것: 4대 정보취약계층 평균 · {start}–{end}년 · {measure}")
show(style(fig1, unit1, height=420))
if ds1 == "원점수":
    gen = data[(data["dataset"] == "원점수") & (data["group"] == "일반국민") & (data["year"] == end)]
    gen = gen.set_index("sector")["value"]
    st.caption(f"원점수로 보면 일반국민도 접근({gen['접근']:.1f}점)에 비해 역량({gen['역량']:.1f}점)이 낮습니다. "
               "접근과 역량은 서로 다른 문항으로 잰 점수라, 두 점수의 차이는 참고로만 봅니다.")
    if start <= 2024 < end:
        st.warning("활용 원점수는 2025년에 모든 집단에서 약 12점 뛰었습니다(일반국민 57.9 → 70.6). "
                   "보고서에 이유가 없어 2024→2025 활용 원점수 변화는 해석하지 않습니다.",
                   icon=":material/warning:")

gap0 = v0["접근"] - v0["역량"]
evidence(
    "01",
    f"{start}→{end}년 변화는 " + ", ".join(f"{sec} {v1[sec] - v0[sec]:+.1f}" for sec in SECTORS) +
    f"입니다. 접근과 역량의 차이는 {gap0:.1f} → **{gap1:.1f}점**으로 {change_phrase(gap1 - gap0)}.",
    "기기와 인터넷이 갖춰진 뒤에도 남는 격차는 기술을 '실제로 쓰는 과정'에서 생길 가능성이 있습니다. "
    "이는 HCI가 다루는 사용 과정의 문제입니다.",
    "보급률이 아니라 과업 수행으로 보면 격차가 더 구체적으로 드러날 것이다(→ STEP 03에서 확인).",
    "서비스의 성공 지표를 도달률·가입자 수만이 아니라 **과업 완료율**로 정하는 근거",
    "역량은 '할 수 있다'는 자기보고 값이며, 실제 과업 성공률을 관찰한 값이 아닙니다. 보고서 표 1·3·4·5 (p.21–27)")
with st.expander("용어 풀이: 접근·다루는 능력(역량)·활용, 일반국민 = 100 기준"):
    st.markdown("- **접근**: 기기 보유와 인터넷 상시 접속 가능 여부\n"
                "- **역량**: PC·모바일 기기를 다루는 능력(자기보고)\n"
                "- **활용**: 인터넷 이용 여부, 서비스 이용 다양성, 심화 활용 정도\n"
                "- **일반국민 = 100 기준**(상대 수준): 일반국민을 100으로 둘 때 취약계층의 수준\n"
                "- **차이**: 두 상대 지표의 점수 차이. 사람 수의 비율이 아닙니다.")

# ── STEP 02. 사용자 분석 (묶은 막대, 10주차 3-2) ───────────────
step_intro("02", "누구에게 격차가 나타나는가?", "step2",
           "접근은 모든 계층이 비슷하지만, 다루는 능력(역량)은 계층마다 크게 다릅니다.",
           f"{end}년 · 분석 기간의 마지막 연도")

groups = st.multiselect("비교할 계층", GROUP_OPTIONS, default=GROUPS4, key="groups")
s2 = rel[(rel["year"] == end) & rel["group"].isin(groups) & rel["sector"].isin(SECTORS)]
if s2.empty:
    st.info("비교할 계층을 하나 이상 고르면 차트와 설명이 나타납니다.", icon=":material/touch_app:")
else:
    order = s2[s2["sector"] == "역량"].sort_values("value")["group"].tolist()  # 역량이 낮은 계층부터
    fig2 = px.bar(s2, x="group", y="value", color="sector", barmode="group", text_auto=".1f",
                  color_discrete_map=COLORS, category_orders={"group": order, "sector": SECTORS},
                  labels={"group": "", "value": "일반국민 = 100", "sector": "부문"})
    fig2.update_traces(textposition="outside", cliponaxis=False)
    ref_line(fig2, 100, "일반국민<br>= 100")
    fig2.update_yaxes(range=[0, 115])
    st.caption(f"현재 보는 것: {end}년 · {', '.join(order)} · 역량이 낮은 계층부터")
    show(style(fig2, "일반국민 = 100", height=420, legend=True, right=80))

    w2 = s2.pivot_table(index="group", columns="sector", values="value")
    low = w2["역량"].idxmin()
    evidence(
        "02",
        f"선택한 계층의 접근은 {w2['접근'].min():.1f}–{w2['접근'].max():.1f}로 고르지만, 역량은 "
        f"{w2['역량'].min():.1f}–{w2['역량'].max():.1f}로 **{w2['역량'].max() - w2['역량'].min():.1f}점** 벌어집니다. "
        f"역량이 가장 낮은 계층은 **{low}** ({w2.loc[low, '역량']:.1f})입니다.",
        "같은 '정보취약계층'이라도 격차의 크기가 달라, 하나의 사용자 집단으로 묶어 설계하기 어렵습니다.",
        "역량 격차가 큰 집단을 먼저 조사하면 다른 집단에서도 나타날 사용성 문제를 더 일찍 발견할 것이다.",
        f"사용자 조사 표본을 계층별로 나눠 모집하고, 역량이 가장 낮은 **{low}** 집단을 우선 조사 대상으로 선정",
        "계층 안의 다양성(장애 유형, 연령, 소득 등)은 이 표로 알 수 없습니다. 계층마다 연령 구성이 달라(장애인 7–69세, "
        "저소득층 7–74세, 농어민 15세 이상, 고령층 55세 이상) 계층 간 차이에는 연령 차이도 섞여 있습니다. "
        "4대 계층 평균은 계층별 인구 규모를 고려한 가중 평균입니다. 보고서 표 3·4·5 (p.23–27)")

# 자세히 보기: 연도별 추이(정보를 한꺼번에 다 보여주지 않고 필요할 때 펼쳐 보게 합니다)
with st.expander(f"계층별 연도 추이 자세히 보기 ({start}–{end}년)", icon=":material/show_chart:"):
    sector2 = st.selectbox("부문", ["역량", "접근", "활용"], key="sector2")
    trend2 = rel[rel["group"].isin(groups) & (rel["sector"] == sector2)
                 & rel["year"].between(start, end)].sort_values("year")
    if trend2.empty:
        st.info("위에서 비교할 계층을 하나 이상 고르세요.", icon=":material/touch_app:")
    else:
        fig2b = px.line(trend2, x="year", y="value", color="group", symbol="group", markers=True,
                        color_discrete_map=GROUP_COLORS, labels={"year": "연도", "value": "일반국민 = 100"})
        fig2b.update_traces(line_width=2, marker_size=8)
        for g, v in trend2[trend2["year"] == end].set_index("group")["value"].items():
            fig2b.add_annotation(x=end, y=v, showarrow=False, xanchor="left", xshift=10,
                                 text=f"<span style='color:{GROUP_COLORS[g]}'>●</span> {g} {v:.1f}",
                                 font=dict(color=NAVY, size=13))
        fig2b.add_hline(y=100, line_dash="dot", line_color=MUTED)
        fig2b.update_xaxes(dtick=1, tickformat="d", range=[start - 0.2, end + 0.5])
        fig2b.update_yaxes(range=[0, 108])
        show(style(fig2b, "일반국민 = 100", height=360))
        st.caption(f"{sector2}, 일반국민 = 100 기준 · 선 끝의 이름과 값으로 계층을 구분합니다.")

# ── STEP 03. 과업 분석 (가로 막대) ★핵심 ─────────────────────────
step_intro("03", "어떤 과업에서 격차가 나타나는가?", "step3",
           "같은 계층이라도 과업마다 격차의 크기가 다릅니다.",
           "2025년 · PC·모바일 이용 능력 7개 과업")

k1, k2, _ = st.columns([1, 1, 1])
device = k1.segmented_control("기기", ["모바일", "PC"], default="모바일", required=True, key="device")
target3 = k2.selectbox("일반국민과 비교할 계층", GROUP_OPTIONS, index=1, key="target3")

def task_rows(device, group):
    """STEP 03·06 공통: 선택한 기기의 7개 과업에서 일반국민과 group의 값, 격차(격차가 큰 순서), 7개 평균 격차."""
    dev = ability[ability["sector"] == device]
    wide = dev.pivot_table(index="item", columns="group", values="value")
    avg_gap = wide.loc["7개 항목 평균", "일반국민"] - wide.loc["7개 항목 평균", group]
    wide = wide.drop("7개 항목 평균")
    gap = (wide["일반국민"] - wide[group]).sort_values(ascending=False)  # 격차가 큰 과업부터
    rows = dev[dev["group"].isin(["일반국민", group]) & (dev["item"] != "7개 항목 평균")].copy()
    rows["유형"] = rows["item"].map(lambda i: TASK_TYPES[i][0])   # 연구자 정의 분류(조사 데이터 아님)
    return rows, gap, avg_gap


def task_chart(rows, group, gap):
    """STEP 03·06 공통 가로 막대: 일반국민(회색) vs group(네이비), 격차가 큰 과업이 위.
    rows에 축 이름('과업' 열)을 붙입니다(STEP 03 표에서는 이 열을 빼고 보여 줌)."""
    def task_label(i):
        """축 이름: 과업 이름 / 회색 = 상호작용 유형(연구자 분류) / 주황 = 격차(조사 데이터)"""
        return (f"{i}<br><span style='color:{MUTED}'>{TASK_TYPES[i][0]}</span> · "
                f"<span style='color:{GAP_TEXT}'><b>{gap_label(gap[i])}</b></span>")

    rows["과업"] = rows["item"].map(task_label)
    # [수업 밖] orientation="h": 과업 이름이 길어 막대를 가로로 눕힙니다.
    # 가로 막대에서는 category_orders의 첫 항목이 맨 위에 옵니다 → 격차가 큰 과업부터 넣습니다.
    fig = px.bar(rows, x="value", y="과업", color="group", orientation="h", barmode="group",
                 text_auto=".1f", color_discrete_map={"일반국민": BASE, group: FOCUS},
                 category_orders={"과업": [task_label(i) for i in gap.index], "group": [group, "일반국민"]},
                 labels={"value": "'할 수 있다' 응답 비율(%)", "과업": "", "group": ""})
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_xaxes(range=[0, 100])
    # [수업 밖] traceorder="reversed": 범례 순서를 막대의 위아래 순서(일반국민이 위)와 맞춥니다.
    fig.update_layout(legend_traceorder="reversed")
    return fig


s3, gap3, avg_gap3 = task_rows(device, target3)
fig3 = task_chart(s3, target3, gap3)
st.caption(f"현재 보는 것: {device} · 일반국민과 {target3} · 격차가 큰 과업이 위 · "
           "회색 글씨 = 상호작용 유형(연구자 분류), 주황 글씨 = 격차(조사 데이터)")
show(style(fig3, "", "'할 수 있다' 응답 비율(%)", height=600, legend=True))

# 유형 비교: 기기마다 '의사소통' 과업과 '기기 간 전환' 과업이 하나씩 있습니다(연구자 분류, 새 점수 없음).
comm = [i for i in gap3.index if TASK_TYPES[i][0] == "의사소통"][0]
move = [i for i in gap3.index if TASK_TYPES[i][0] == "기기 간 전환"][0]
rank_move = list(gap3.index).index(move) + 1          # 격차 순위(1 = 가장 큼)
NOTE = " (과업 유형 분류는 연구자 정의이며, 검증은 향후 과제입니다)"
if gap3[move] > gap3[comm]:
    pattern = (f"기기 간 전환 과업 '{move}'({gap3[move]:.1f}%p)은 7개 중 {rank_move}번째로 격차가 크고, "
               f"의사소통 과업 '{comm}'({gap3[comm]:.1f}%p)보다 격차가 큽니다{NOTE}.")
else:
    pattern = (f"이 조건에서는 의사소통 과업 '{comm}'({gap3[comm]:.1f}%p)의 격차가 기기 간 전환 과업 "
               f"'{move}'({gap3[move]:.1f}%p)보다 크거나 같아, 유형에 따른 차이가 나타나지 않습니다{NOTE}.")
evidence(
    "03",
    f"{device}에서 {target3}의 격차는 **{gap3.index[0]}** {gap3.iloc[0]:.1f}%p로 가장 크고, "
    f"**{gap3.index[-1]}** {gap3.iloc[-1]:.1f}%p로 가장 작습니다(7개 평균 {avg_gap3:.1f}%p). {pattern}",
    "두 기기와 서로 다른 저장 구조를 오가는 과업은 여러 정보를 동시에 붙잡아 두어야 해 작업기억 부담이 클 수 "
    "있습니다(Cowan, 2001; Sweller, 1988). 메신저 전송은 이미 익숙한 정신 모형을 재사용합니다(Ziefle & Bay, 2004).",
    "기기 간 이동을 한 흐름으로 묶고 저장 위치를 화면에 보여 주면, 격차가 큰 과업의 성공률이 높아진다.",
    "사용성 테스트 과업을 **격차가 큰 순서**로 우선 선정 (예: 서류 업로드 → 파일 이동·전송 과업)",
    "상호작용 유형은 연구자가 정한 분류이며 조사 데이터가 아닙니다. 과업의 단계 수나 인지 부하는 측정되지 않았고, "
    "PC에서는 유형별 차이가 뚜렷하지 않습니다. '파일을 컴퓨터로 이동'은 컴퓨터가 있어야 할 수 있는 과업이라, 격차의 "
    "일부는 작업기억 부담이 아니라 기기 보유 차이일 수 있습니다(이 조사의 과업 응답만으로는 나눌 수 없음). "
    "보고서 표 7·8 (p.31), 자기보고")
st.info(PRIORITY_NOTE, icon=":material/priority_high:")
with st.expander("과업 분류 기준 (연구자 정의) · 개념 예시", icon=":material/category:"):
    st.markdown("조사가 측정한 것은 과업별 '할 수 있다' 응답 비율뿐입니다. 아래 분류는 과업의 상호작용 방식을 설명하기 위해 "
                "이 프로젝트가 정한 것이며, 난이도 점수나 인지 부하 값을 만들지 않았습니다.")
    st.dataframe(pd.DataFrame([(k, v[0], v[1]) for k, v in TASK_TYPES.items()],
                              columns=["과업", "상호작용 유형", "분류 이유"]),
                 hide_index=True, width="stretch")
    st.caption("개념 예시 '휴대폰 사진을 컴퓨터로 옮기기' (실험 결과가 아닌 설명용 예시)")
    d1, d2 = st.columns(2, border=True)
    d1.markdown("**기억에 의존하는 화면**\n1. 설정 안의 'USB 연결 방식' 위치를 기억\n2. '파일 전송(MTP)' 같은 용어를 알아야 함\n"
                "3. 컴퓨터의 저장 폴더 경로를 기억\n4. 실패해도 이유를 알려주지 않음")
    d2.markdown("**화면이 알려주는 화면**\n1. 연결하면 '사진 옮기기' 버튼이 바로 나타남\n2. 쉬운 말로 다음 단계를 안내\n"
                "3. 진행 상황과 저장 위치를 화면에 표시\n4. 실패하면 다음에 할 일을 안내하고 되돌릴 수 있음")

# ── STEP 04. 사용자 다양성 (묶은 막대) ──────────────────────────
step_intro("04", "고령층은 하나의 사용자 집단인가?", "step4",
           "고령층 안에서도 다루는 능력(역량)은 소득·연령에 따라 크게 다릅니다.",
           "2025년 · 고령층(만 55세 이상) 내부")

split = st.segmented_control("고령층을 나누는 기준", ["연령", "월가구소득", "성별"],
                             default="연령", required=True, key="split")
s4 = elder_all[(elder_all["item"] == split) & elder_all["sector"].isin(SECTORS)]
elder_comp = elder_all[(elder_all["group"] == "고령층 전체") & (elder_all["sector"] == "역량")]["value"].iloc[0]
fig4 = px.bar(s4, x="group", y="value", color="sector", barmode="group", text_auto=".1f",
              color_discrete_map=COLORS,
              category_orders={"sector": SECTORS, "group": s4["group"].unique().tolist()},
              labels={"group": "", "value": "일반국민 = 100", "sector": "부문"})
fig4.update_traces(textposition="outside", cliponaxis=False)
ref_line(fig4, 100, "일반국민<br>= 100")
ref_line(fig4, elder_comp, f"고령층 전체<br>역량 {elder_comp:.1f}", color=GAP_TEXT, dash="dash")
fig4.update_yaxes(range=[0, 115])
st.caption(f"현재 보는 것: 고령층 · {split}별 · 2025년")
show(style(fig4, "일반국민 = 100", height=420, legend=True, right=90))

comp4 = elder_all[(elder_all["sector"] == "역량") & elder_all["item"].isin(["연령", "월가구소득", "성별"])]
spread = comp4.groupby("item")["value"].max() - comp4.groupby("item")["value"].min()  # 기준별 최고 − 최저
cur = s4[s4["sector"] == "역량"].set_index("group")["value"]
evidence(
    "04",
    f"{split}에 따라 고령층의 역량은 {cur.min():.1f} ({cur.idxmin()})에서 {cur.max():.1f} ({cur.idxmax()})까지 "
    f"**{cur.max() - cur.min():.1f}점** 벌어집니다. 기준별 역량 차이는 연령 {spread['연령']:.1f}점, "
    f"월가구소득 {spread['월가구소득']:.1f}점, 성별 {spread['성별']:.1f}점입니다.",
    "나이에 따른 평균적인 처리 속도 변화(Salthouse, 1996)만으로는 같은 고령층 안의 큰 차이를 설명하기 어렵습니다. "
    "기술 사용은 교육·경험·자기효능감과 함께 설명됩니다(Czaja et al., 2006).",
    "숙련도에 따라 안내 수준을 고를 수 있는 포용적 설계(Newell & Gregor, 2000)는 하나의 '고령층 모드'보다 "
    "다양한 사용자의 과업 성공률을 높인다.",
    "페르소나와 조사 표본을 나이 하나가 아니라 **소득·디지털 경험 수준**으로 나눠 구성",
    "연령과 소득은 서로 겹쳐 있어(나이가 많을수록 소득이 낮은 경향) 집계표로 각각의 영향을 나눌 수 없습니다. "
    "고령층 = 일반국민 표본 중 만 55세 이상 2,300명. 보고서 제3-2장 표 1 (p.84)")

def reason_chart(group, bold, mark=""):
    """STEP 05·06 공통 가로 막대: AI 미이용 이유, 일반국민(회색) vs group(네이비), group이 많이 고른 이유가 위.
    bold 이유는 글자를 굵게 하고 mark(예: ' · 장애인 3위')를 붙여 찾기 쉽게 합니다(색만으로 구분하지 않음)."""
    reasons = data[(data["dataset"] == "AI비이용이유") & data["group"].isin(["일반국민", group])].copy()
    # 가로 막대에서는 첫 항목이 맨 위 → 많이 고른 이유부터(내림차순) 넣습니다.
    order = reasons[reasons["group"] == group].sort_values("value", ascending=False)["item"].tolist()
    label = {i: (f"<b>{i}{mark}</b>" if i == bold else i) for i in order}
    reasons["이유"] = reasons["item"].map(label)
    fig = px.bar(reasons, x="value", y="이유", color="group", orientation="h", barmode="group",
                 text_auto=".1f", color_discrete_map={"일반국민": BASE, group: FOCUS},
                 category_orders={"이유": [label[i] for i in order], "group": [group, "일반국민"]},
                 labels={"value": "응답 비율(%)", "이유": "", "group": ""})
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_xaxes(range=[0, 80])   # 막대 끝 값 글자(최대 62.0)가 좁은 화면에서도 잘리지 않게 여유
    fig.update_layout(legend_traceorder="reversed")  # 범례 순서 = 막대 위아래 순서
    return fig, reasons


# ── STEP 05. 인간–AI 상호작용 (막대 + 가로 막대) ★핵심 ────────────
step_intro("05", "AI 시대에도 격차는 존재하는가?", "step5",
           "AI를 쓰지 않는 이유가 계층마다 다릅니다: 저소득층은 비용·기기, 고령층은 쓰는 법·어려움.",
           "2025년 · 보고서 부록 1")

target5 = st.selectbox("일반국민과 비교할 계층", GROUP_OPTIONS, index=1, key="target5")
g1, g2 = st.columns(2, gap="large")   # 관련된 숫자끼리 묶습니다: 경험률 / 배우는 것에 대한 자신감
with g1:
    st.markdown("**AI 서비스를 써 본 적이 있다**")
    a, b = st.columns(2)
    a.metric("일반국민", f"{ai_exp['일반국민']:.1f}%")
    b.metric(target5, f"{ai_exp[target5]:.1f}%", f"{ai_exp[target5] - ai_exp['일반국민']:+.1f}%p",
             delta_description="일반국민 대비", delta_color="off")
with g2:
    st.markdown("**'새로운 AI 앱·제품을 배우는 것이 어렵지 않다'**")
    a, b = st.columns(2)
    a.metric("일반국민", f"{ai_learn['일반국민']:.1f}%")
    b.metric(target5, f"{ai_learn[target5]:.1f}%", f"{ai_learn[target5] - ai_learn['일반국민']:+.1f}%p",
             delta_description="일반국민 대비", delta_color="off")

hi = comp25[GROUPS4].idxmax()   # 4대 계층 중 기존 역량이 가장 높은 계층(데이터로 찾음)
left, right = st.columns(2, gap="large")
with left:
    # AI 경험률(%)만 막대로 그립니다. 기존 역량(일반국민 = 100)은 막대 이름에 글씨로만 적어 단위를 섞지 않습니다.
    order_a = ["일반국민"] + comp25[GROUPS4].sort_values(ascending=False).index.tolist()  # 역량이 높은 계층부터
    s5a = pd.DataFrame({"group": order_a,
                        "역량": [100.0] + [comp25[g] for g in order_a[1:]],
                        "AI 경험률": [ai_exp[g] for g in order_a]})
    s5a["계층"] = [f"{g}<br>(역량 {v:.1f})" for g, v in zip(s5a["group"], s5a["역량"])]
    s5a["구분"] = ["일반국민(기준)" if g == "일반국민" else (target5 if g == target5 else "다른 계층")
                 for g in s5a["group"]]
    fig5a = px.bar(s5a, x="계층", y="AI 경험률", color="구분", text_auto=".1f",
                   color_discrete_map={"일반국민(기준)": BASE, target5: FOCUS, "다른 계층": OTHER},
                   category_orders={"계층": s5a["계층"].tolist()},
                   labels={"계층": "", "AI 경험률": "AI 서비스 경험률 (%)", "구분": ""})
    fig5a.update_traces(textposition="outside", cliponaxis=False)
    fig5a.add_hline(y=ai_exp["일반국민"], line_dash="dot", line_color=MUTED,
                    annotation_text=f"일반국민 {ai_exp['일반국민']:.1f}%", annotation_position="top right",
                    annotation_font_color=MUTED)
    fig5a.update_yaxes(range=[0, 70])
    share = ai_exp[hi] / ai_exp["일반국민"] * 100   # 일반국민 경험률 대비 몇 % 수준인지(CSV 값으로 계산)
    st.markdown("**역량이 일반국민에 가까운 계층도 AI 경험률은 크게 낮다**")
    st.caption(f"{hi}: 역량 {comp25[hi]:.1f}(일반국민 = 100)이지만 AI 경험률 {ai_exp[hi]:.1f}%로 "
               f"일반국민({ai_exp['일반국민']:.1f}%)의 {share:.0f}% 수준 · 막대 = AI 경험률(%), "
               "괄호 = 기존 역량(일반국민 = 100) · 네이비 = 선택한 계층")
    show(style(fig5a, "AI 서비스 경험률 (%)", height=420))
with right:
    fig5, reasons = reason_chart(target5, HARD)   # '이용방법이 어려워서'를 굵게
    st.markdown("**AI를 쓰지 않는 이유**")
    st.caption(f"AI를 써 본 적 없는 응답자 중 비율(%) · 복수응답 · {target5}에서 많이 고른 이유가 위")
    show(style(fig5, "", "응답 비율(%) · AI 비이용자 중", height=420, legend=True))

top_t = reasons_wide[target5].idxmax()
top_elder = reasons_wide["고령층"].idxmax()   # 고령층이 가장 많이 고른 이유(선택과 상관없이 항상 표시)


def excess_text(group, n=2):
    """그 계층이 일반국민보다 더 많이 고른(차이 > 0) 비이용 이유 상위 n개를 글로 씁니다(CSV 값으로 계산)."""
    excess = (reasons_wide[group] - reasons_wide["일반국민"]).sort_values(ascending=False)
    excess = excess[excess > 0].head(n)
    return ", ".join(f"'{item}'(+{diff:.1f}%p)" for item, diff in excess.items())


# 장벽의 종류 비교: 역량이 높은 계층(hi)과 역량이 가장 낮은 고령층이 일반국민보다 '더 많이' 고른 이유가 다릅니다.
evidence(
    "05",
    f"AI를 쓰지 않는 이유로 일반국민보다 더 많이 고른 것은 **{hi}은 비용·기기**({excess_text(hi)}), "
    f"**고령층은 쓰는 법·어려움**({excess_text('고령층')})입니다. {hi}은 다루는 능력(역량)이 "
    f"{comp25[hi]:.1f}로 일반국민에 가깝지만 AI 경험률은 {ai_exp[hi]:.1f}%입니다(일반국민 {ai_exp['일반국민']:.1f}%). "
    f"'이용방법이 어려워서'는 일반국민도 {reasons_wide.loc[HARD, '일반국민']:.1f}%가 골랐습니다. "
    f"고령층이 가장 많이 고른 이유는 '{top_elder}' ({reasons_wide.loc[top_elder, '고령층']:.1f}%, "
    f"일반국민 {reasons_wide.loc[top_elder, '일반국민']:.1f}%)입니다."
    + ("" if target5 == "고령층" else
       f" {target5}에서 가장 많이 고른 이유는 '{top_t}' ({reasons_wide.loc[top_t, target5]:.1f}%)입니다."),
    f"2025년 기준 AI 이용에도 격차가 있으며, 그 장벽은 한 종류가 아닐 수 있습니다. {hi}에서는 STEP 01에서 거의 "
    "해결된 것으로 보이는 '접근' 문제(비용·기기)가 AI 이용에서는 장벽으로 나타날 가능성이 있습니다. 고령층에서는 AI가 무엇을 하는지에 대한 정신 모형, 발견 가능성·학습 "
    f"용이성의 문제일 가능성이 있습니다(Norman, 2013; Nielsen, 1993). {hi}과 고령층은 '필요성이 없어서'가 1위라"
    "(장애인은 '잘 몰라서'가 1위), 가치를 알리는 첫 이용(온보딩)도 함께 봐야 합니다.",
    "장벽의 종류에 맞춘 개입이 효과가 다르다. 고령층 비이용자에게는 활용 예시와 추천 질문을 보여 주는 온보딩이 "
    f"빈 입력창보다 첫 과업 성공률을 높이고, {hi}에게는 화면 개선보다 비용·기기 조건(무료 범위 안내, 이미 쓰는 "
    "기기·메신저 안에서 이용)이 먼저 이용으로 이어진다.",
    f"조사를 장벽 종류별로 나눔: 고령층은 **첫 이용 과정의 사용성 테스트**, {hi}은 **비용·기기 조건을 묻는 사용자 조사**",
    "역량과 AI 경험률은 집단 평균을 나란히 적은 것으로 상관·인과 분석이 아닙니다. 비이용 이유는 비이용자 대상 복수응답(문28)이며, "
    "'어렵다'는 응답은 인지 부하 측정값이 아닙니다. 계층마다 연령 구성이 달라(장애인 7–69세, 저소득층 7–74세, "
    "농어민 15세 이상, 고령층 55세 이상) 계층 간 차이에는 연령 차이도 섞여 있습니다. 보고서 부록1 그림 1·3·7 (p.293–299)")

# ── STEP 06. UX 리서치 플래너 ★핵심 기능 ───────────────────────────
# 계산은 planner.py, 규칙·문장 틀은 research_rules.py에 있습니다. 여기서는 그 결과를 화면에 놓기만 합니다.
step_intro("06", "UX 리서치 플래너: 누구를, 어떤 과업으로 조사할까?", "step6",
           "대상 집단과 서비스를 고르면 STEP 02–05의 데이터로 조사 계획서 초안을 만듭니다.",
           "이 대시보드의 핵심 기능", badge="핵심 기능")
st.caption("수치는 모두 CSV에서 읽고, 문장은 research_rules.py에 적어 둔 틀로 만듭니다. "
           "가중치·위험 점수·개선 효과 수치는 만들지 않았습니다.")
q1, q2, _ = st.columns([1, 1.2, 0.8])
who = q1.selectbox("대상 집단", R.GROUPS, index=0, key="dds_group")
service = q2.segmented_control("서비스 유형", list(R.SERVICES), default="모바일", required=True, key="dds_service")
# 이 대시보드가 데이터에서 설계 검증까지 이어 가는 흐름(발표 내용과 같은 순서, 계산 없음)
st.html('<p class="ba-flow">공공데이터 → 문제 발견 → HCI 해석 → 설계 가설 → 사용자 테스트</p>')

plan = P.build_plan(data, who, service)
brief = P.to_markdown(plan)
# 라벨은 글자로 뜻을 적고(색만으로 구분하지 않음), 색은 대시보드의 다른 곳과 같은 뜻으로 씁니다.
LABEL_BADGE = {P.FACT: ":blue-badge[데이터 사실]", P.PROPOSAL: ":gray-badge[조사 제안]",
               P.HYPOTHESIS: ":orange-badge[설계 가설]", P.MORE: ":red-badge[추가 조사 필요]",
               P.LIMIT: ":gray-badge[한계]"}


def plan_items(items):
    """계획의 각 줄: 라벨 + 내용, 그 아래 작은 글씨로 '근거: STEP, 지표, 수치'."""
    for it in items:
        st.markdown(md(f"{LABEL_BADGE[it['label']]} {it['text']}"))
        st.caption(md(f"근거: {it['basis']}"))


if plan["status"] == P.MORE:
    st.warning("**추가 조사 필요** · 이 조합은 계획을 만들 데이터가 부족해 계획을 만들지 않았습니다.\n\n"
               + "\n".join(f"- {m}" for m in plan["missing"]), icon=":material/report:")
else:
    sec = plan["sections"]
    with st.container(key="plan-sec-1"):
        st.markdown(f"##### {sec[0]['title']}")
        plan_items(sec[0]["items"])
        # 표는 전체 폭으로 두어 지표 이름·단위·근거가 잘리지 않게 합니다.
        st.dataframe(plan["table"], hide_index=True, width="stretch", column_config={
            "지표": st.column_config.TextColumn(width="large"),
            who: st.column_config.NumberColumn(format="%.1f"),
            "일반국민": st.column_config.NumberColumn(format="%.1f"),
            "차이": st.column_config.NumberColumn(format="%+.1f"),
            "단위": st.column_config.TextColumn(width=120),
            "근거": st.column_config.TextColumn(width="medium")})
        st.caption("차이 = 대상 집단 − 일반국민. 점(일반국민 = 100 기준)과 %는 단위가 달라 서로 비교하지 않습니다.")
        # 근거 차트: 새 차트가 아니라 STEP 03·05와 같은 함수에 선택 조건만 넣어 다시 그립니다.
        if plan["kind"] == "과업":
            rows6, gap6, _ = task_rows(plan["sector"], who)
            gap6 = gap6[P.task_focus(data, who, plan["sector"])[1].index]   # 막대 순서 = 플래너 목록 순서(동점 기준 포함)
            st.caption(f"현재 보는 것: {plan['sector']} · 일반국민과 {who} · 격차가 큰 과업이 위 (STEP 03과 같은 차트)")
            show(style(task_chart(rows6, who, gap6), "", "'할 수 있다' 응답 비율(%)", height=560, legend=True))
        else:
            need_rank = int(reasons_wide[who].rank(ascending=False, method="min")[R.NEED])
            fig6, _ = reason_chart(who, R.NEED, mark=f" · {who} {need_rank}위")
            st.caption(f"현재 보는 것: AI 미이용 이유 · 일반국민과 {who} · {who}이(가) 많이 고른 이유가 위 · "
                       f"굵은 글씨 = 필요성 부족({who} {need_rank}위) (STEP 05와 같은 차트)")
            show(style(fig6, "", "응답 비율(%) · AI 비이용자 중", height=420, legend=True))
    for left_i, right_i in [(1, 2), (3, 4)]:
        a, b = st.columns(2, gap="large")
        for col, i in [(a, left_i), (b, right_i)]:
            with col.container(key=f"plan-sec-{i + 1}", height="stretch"):
                st.markdown(f"##### {sec[i]['title']}")
                plan_items(sec[i]["items"])
    with st.container(key="plan-sec-6"):
        st.markdown(f"##### {sec[5]['title']}")
        plan_items(sec[5]["items"])
st.caption(PRIORITY_NOTE.replace("**", ""))

# 조사 계획서 초안: 화면과 같은 plan에서 만든 Markdown을 그대로 내려받습니다.
with st.container(key="brief-box"):
    st.markdown("##### 조사 계획서 초안 (.md)")
    st.caption("위 6개 섹션 + 선택 조건 + 데이터 출처 + 해석 한계를 한 파일로 담았습니다. "
               "Notion·Google Docs·GitHub에 그대로 붙여 넣을 수 있습니다.")
    st.download_button(f"조사 계획서 초안 내려받기 · brief_{who}_{service}.md", data=brief.encode("utf-8"),
                       file_name=f"brief_{who}_{service}.md", mime="text/markdown",
                       icon=":material/download:", key="brief_download", type="primary")
    with st.expander("조사 계획서 미리보기", icon=":material/description:"):
        st.markdown(brief)

# 활용 시나리오: 고령층을 위한 AI 서비스 기획자 (숫자는 모두 데이터에서 불러옵니다)
# 펼쳐보기 상자 안에 칸(columns)을 만들면, 아래 내용이 모두 접힌 상자 안에 들어갑니다.
scenario = st.expander("활용 시나리오와 화면 시안 보기 · 고령층도 쉽게 쓰는 AI 서비스를 기획한다면",
                       icon=":material/lightbulb:")
scenario.caption("설명용 사례: 숫자는 조사 데이터에서 불러오고, 기획 절차와 화면 시안은 설명을 위한 예시입니다.")
sc1, sc2 = scenario.columns([1.1, 1], gap="large")
with sc1:
    elder_age = elder_all[(elder_all["item"] == "연령") & (elder_all["sector"] == "역량")].set_index("group")["value"]
    st.markdown(md(
        f"1. **AI 이용 경험률 확인** (STEP 05) · 고령층 {ai_exp['고령층']:.1f}%, 일반국민 {ai_exp['일반국민']:.1f}%\n"
        f"2. **주요 미이용 이유 확인** (STEP 05) · '잘 몰라서' {reasons_wide.loc[KNOW, '고령층']:.1f}% "
        f"(일반국민 {reasons_wide.loc[KNOW, '일반국민']:.1f}%), '이용방법이 어려워서' {reasons_wide.loc[HARD, '고령층']:.1f}% "
        f"(일반국민 {reasons_wide.loc[HARD, '일반국민']:.1f}%)\n"
        f"3. **대상의 디지털 역량 확인** (STEP 02·04) · 고령층 역량 {comp25['고령층']:.1f}, 연령별 "
        f"{elder_age.min():.1f}–{elder_age.max():.1f}, 소득별 {inc.min():.1f}–{inc.max():.1f}\n"
        "4. **조사·테스트 대상 선정** · 연령과 소득을 나눠 AI 비이용 고령자를 모집하고, "
        "첫 화면 이해와 질문 입력을 테스트 과업으로 정함\n"
        "5. **설계 가설 검토** · 오른쪽 개념 시안처럼 활용 예시, 단계별 안내, 오류 복구를 넣은 화면을 "
        "기존 화면과 비교하는 사용성 테스트를 계획 (STEP 07)"))
with sc2:
    st.caption("개념 시안 · 실제 서비스나 검증된 결과가 아닙니다")
    m1, m2 = st.columns(2, border=True)
    with m1:
        st.markdown("**기존 AI 화면**")
        st.markdown(":gray[무엇이든 물어보세요…]")
        st.markdown("- 무엇을 물을지 스스로 떠올려야 함\n- 결과만 보여 주고 다음 단계 없음\n"
                    "- 오류 시 '다시 시도해 주세요'")
    with m2:
        st.markdown("**HCI 기반 개선 시안**")
        st.markdown(":gray-badge[병원 예약 방법] :gray-badge[주민센터 서류] :gray-badge[버스 시간]")
        st.markdown("- **활용 예시**: 누르면 바로 질문 (발견 가능성)\n- **단계 안내**: 1/3 → 2/3 → 3/3 (학습 용이성)\n"
                    "- **오류 복구**: '이렇게 다시 물어보세요' + 상담원 연결")

# ── STEP 07. 후속 검증 ──────────────────────────────────────────
step_intro("07", "무엇을 검증해야 하는가?", "step7",
           "설계 가설은 실제 사용자와 함께 검증해야 합니다(이 프로젝트는 사용자 실험을 하지 않음).",
           "후속 연구 계획")
st.markdown("측정할 것: **과업 성공률 · 수행 시간 · 오류 횟수 · 주관적 난이도**")
with st.expander("측정 지표와 연구 설계 보기", icon=":material/fact_check:"):
    st.markdown("""
| 측정 지표 | 무엇을 보는가 | 측정 방법 예시 |
|---|---|---|
| **과업 성공률** | 도움 없이 과업을 끝낸 비율 | STEP 03·06에서 고른 과업을 수행하게 하고 성공 여부 기록 |
| **수행 시간** | 과업을 끝내기까지 걸린 시간 | 화면 녹화로 시작·종료 시점 측정 |
| **오류 횟수** | 잘못 누르기, 되돌아가기, 도움 요청 횟수 | 관찰자가 기준표로 기록 |
| **주관적 난이도** | 참가자가 느낀 어려움 | 과업 직후 한 문항 난이도 척도(SEQ, Sauro & Dumas, 2009), 작업 부하 척도(NASA-TLX, Hart & Staveland, 1988) |
""")
    st.caption("연구 설계 예시: STEP 02·04에서 고른 집단을 소득·연령별로 나눠 모집 → 기존 화면과 설계 가설 화면을 같은 참가자가 "
               "순서를 바꿔 사용 → 위 지표 비교. 이 대시보드는 이 계획의 출발점을 정할 뿐, 효과를 증명하지 않습니다.")

# ── 데이터와 출처: 표와 내려받기 (11주차 4-1) ─────────────────────
st.space("large")
st.header("데이터와 출처", anchor="data")
st.markdown("화면의 모든 수치는 아래 표에서 그대로 확인할 수 있습니다. 모든 행에 단위, 대상, 보고서 표 번호와 쪽수가 있습니다.")

tables = {
    f"STEP 01 · 4대 계층 평균 {start}–{end}년 ({'일반국민 = 100 기준' if ds1 == '상대수준' else '원점수'})": s1,
    f"STEP 02 · 계층별 {end}년": s2,
    f"STEP 03 · {device} 과업 (일반국민·{target3})": s3.drop(columns="과업"),
    f"STEP 04 · 고령층 {split}별": s4,
    "STEP 05 · AI 경험률과 기존 역량 (집단별)": s5a.drop(columns=["계층", "구분"]),
    f"STEP 05 · AI 비이용 이유 (일반국민·{target5})": reasons.drop(columns="이유"),
    f"STEP 06 · UX 리서치 플래너 근거 데이터 ({who} × {service})": plan["table"],
    "전체 분석용 CSV (384행)": data,
}
choice = st.selectbox("어느 차트의 데이터를 볼까요? (현재 선택한 조건이 반영됩니다)", list(tables), key="table_choice")
table = tables[choice].fillna("")  # 빈 칸(항목 없음)을 'None' 대신 빈 문자열로 표시
if table.empty:
    st.info("선택한 조건에 해당하는 데이터가 없습니다. STEP 02에서 계층을 하나 이상 고르세요.",
            icon=":material/info:")
else:
    # [수업 밖] column_config: 표의 열 이름과 숫자 형식을 보기 좋게 바꿉니다(데이터 값은 그대로).
    st.dataframe(table, hide_index=True, width="stretch", height=320, column_config={
        "dataset": "자료", "year": st.column_config.NumberColumn("연도", format="%d"),
        "group": "집단", "sector": "부문", "item": "항목",
        "value": st.column_config.NumberColumn("값", format="%.1f"),
        "unit": "단위", "base": "대상·기준", "source": "보고서 위치", "page": "쪽"})
    st.download_button("이 표를 CSV로 저장", data=table.to_csv(index=False).encode("utf-8-sig"),
                       file_name="beyond_access_selected.csv", mime="text/csv",
                       icon=":material/download:", key="download")

with st.expander("데이터 한계와 해석할 때 주의할 점", icon=":material/rule:"):
    st.markdown(
        "1. 모든 값은 보고서에 공표된 집계표입니다. 개인 단위 자료가 아니므로 회귀·상관 분석을 하지 않았습니다.\n"
        "2. 역량은 '할 수 있다'는 자기보고입니다. 실제 수행을 관찰한 값이 아닙니다.\n"
        "3. 접근과 역량의 차이(예: 96.6 − 65.9)는 두 상대 지표의 점수 차이입니다. 사람 수의 비율이 아닙니다.\n"
        "4. 활용 원점수는 2025년에 모든 집단에서 약 12점 올랐고 보고서에 설명이 없습니다. 연도 비교는 일반국민 = 100 기준으로 합니다.\n"
        "5. 고령층 내부의 연령·소득·성별은 서로 겹쳐 있어 각각의 영향을 나눌 수 없습니다.\n"
        "6. AI 비이용 이유는 비이용자 대상 복수응답이며, 집단마다 비이용자 규모가 다릅니다.\n"
        "7. 이 조사는 작업기억·인지 부하·뇌 기능을 측정하지 않았습니다.\n"
        "8. 과업의 상호작용 유형은 연구자 분류이며, 설계 방향은 검증하지 않은 가설입니다.\n"
        "9. 계층마다 연령 범위가 다릅니다(장애인 7–69세, 저소득층 7–74세, 농어민 15세 이상, 고령층 55세 이상). "
        "계층 간 차이에는 연령 구성 차이가 섞여 있습니다.\n"
        "10. '파일을 컴퓨터로 이동'처럼 다른 기기가 필요한 과업의 격차에는 기기 보유 차이가 섞여 있을 수 있습니다.\n"
        "11. 제목의 '왜'는 데이터로 증명한 것이 아니라, 데이터(어디서·누구에게)와 이론을 연결해 세운 가설입니다. "
        "확인은 STEP 07의 후속 검증이 할 일입니다.")

with st.expander("이 대시보드에 적용한 설계 원칙", icon=":material/design_services:"):
    st.markdown("- 위젯을 영향을 주는 차트 바로 위에 두고, 차트마다 '현재 보는 것'을 적어 조건을 기억할 필요가 없게 했습니다(기억보다 인식).\n"
                "- 범례 대신 선 끝에 이름과 값을 적었습니다. 색을 외우지 않아도 읽힙니다.\n"
                "- 색은 모든 차트에서 같은 뜻입니다: :blue[청록 = 접근], :orange[주황 = 역량·격차], 회색 = 일반국민(기준), 네이비 = 선택한 계층.\n"
                "- 모든 STEP을 같은 순서(질문 → 차트 → 관찰·해석·가설)로 구성하고, 자세한 내용은 펼쳐 보게 했습니다.")

with st.expander("참고문헌", icon=":material/menu_book:"):
    st.markdown(
        "- 과학기술정보통신부·한국지능정보사회진흥원 (2026). 2025 디지털정보격차 실태조사 보고서. "
        f"[NIA 자료실]({REPORT_URL})\n"
        "- Cowan, N. (2001). The magical number 4 in short-term memory. *Behavioral and Brain Sciences, 24*(1), "
        "87–114. https://doi.org/10.1017/S0140525X01003922\n"
        "- Czaja, S. J., Charness, N., Fisk, A. D., Hertzog, C., Nair, S. N., Rogers, W. A., & Sharit, J. (2006). "
        "Factors predicting the use of technology. *Psychology and Aging, 21*(2), 333–352. "
        "https://doi.org/10.1037/0882-7974.21.2.333\n"
        "- Hart, S. G., & Staveland, L. E. (1988). Development of NASA-TLX (Task Load Index): Results of empirical and "
        "theoretical research. In *Advances in Psychology* (pp. 139–183). Elsevier. "
        "https://doi.org/10.1016/S0166-4115(08)62386-9\n"
        "- Newell, A. F., & Gregor, P. (2000). \"User sensitive inclusive design\" — in search of a new paradigm. "
        "*Proceedings of CUU 2000*, 39–44. https://doi.org/10.1145/355460.355470\n"
        "- Nielsen, J. (1993). *Usability engineering*. Academic Press.\n"
        "- Nielsen, J., & Molich, R. (1990). Heuristic evaluation of user interfaces. *Proceedings of CHI '90*, "
        "249–256. https://doi.org/10.1145/97243.97281\n"
        "- Norman, D. A. (2013). *The design of everyday things* (Revised and expanded ed.). Basic Books.\n"
        "- Salthouse, T. A. (1996). The processing-speed theory of adult age differences in cognition. "
        "*Psychological Review, 103*(3), 403–428. https://doi.org/10.1037/0033-295X.103.3.403\n"
        "- Sauro, J., & Dumas, J. S. (2009). Comparison of three one-question, post-task usability questionnaires. "
        "*Proceedings of CHI 2009*, 1599–1608. https://doi.org/10.1145/1518701.1518946\n"
        "- Sweller, J. (1988). Cognitive load during problem solving: Effects on learning. *Cognitive Science, 12*(2), "
        "257–285. https://doi.org/10.1207/s15516709cog1202_4\n"
        "- W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. https://www.w3.org/TR/WCAG22/\n"
        "- Ziefle, M., & Bay, S. (2004). Mental models of a cellular phone menu. Comparing older and younger novice "
        "users. In *Mobile Human-Computer Interaction – MobileHCI 2004* (Lecture Notes in Computer Science, "
        "pp. 25–37). Springer. https://doi.org/10.1007/978-3-540-28637-0_3")

with st.expander("AI 사용 내역", icon=":material/smart_toy:"):
    st.markdown(
        "- **ChatGPT (OpenAI)**: 초기 주제 탐색과 주요 수치 조사. 제시된 수치는 모두 보고서 원문과 대조했습니다.\n"
        "- **Claude (Anthropic)**: 보고서 표·그림 수치의 판독과 대조, 전처리·대시보드 코드 작성, 디자인 개선, "
        "선행연구 서지 확인, 브라우저 테스트.\n"
        "- 연구 질문, 해석의 범위, 최종 판단은 작성자가 정했고, 모든 수치는 원문 쪽수로 확인할 수 있습니다.")

st.caption(f"{SOURCE} · 국가승인통계 제120017호 · 2026-2 산업데이터시각화 개인 프로젝트 · 송진우")
