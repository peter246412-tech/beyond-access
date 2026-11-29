"""
앱 기능 테스트 (Streamlit 공식 AppTest: 브라우저 없이 app.py를 실제로 실행하고 위젯을 조작합니다)
실행: python -m pytest tests -q        (pytest는 개발용. 배포용 requirements.txt에는 넣지 않습니다)

확인하는 것: 기본 핵심 수치, 기간·지표·계층·기기·고령층 기준·AI 계층 변경, 빈 선택,
           화면 숫자와 CSV의 일치, 표(CSV 다운로드 내용)와 차트 데이터의 일치, 설계 의사결정 지원의 모든 조합
"""
from itertools import combinations
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).parent.parent
APP = str(ROOT / "app.py")
DATA = pd.read_csv(ROOT / "data" / "digital_divide_2025.csv")
GROUPS4 = ["장애인", "고령층", "저소득층", "농어민"]
OPTIONS = GROUPS4 + ["4대 계층 평균"]


def run_app(**state):
    """위젯 값을 session_state로 넣고 앱을 한 번 실행합니다."""
    at = AppTest.from_file(APP, default_timeout=30)
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception, at.exception
    return at


def rel(year, sector, group="4대 계층 평균"):
    row = DATA[(DATA["dataset"] == "상대수준") & (DATA["year"] == year)
               & (DATA["sector"] == sector) & (DATA["group"] == group)]
    return row["value"].iloc[0]


def test_기본_화면의_핵심_수치():
    at = run_app()
    m = [x.value for x in at.metric][:3]
    assert m == ["96.6", "65.9", "30.7점"]
    assert [x.delta for x in at.metric][:3] == ["+2.2", "+2.1", "+0.1"]


@pytest.mark.parametrize("start,end", [(s, e) for s in range(2021, 2026) for e in range(s, 2026)])
def test_모든_기간에서_핵심_수치가_CSV와_같다(start, end):
    at = run_app(years=(start, end))
    acc, comp = rel(end, "접근"), rel(end, "역량")
    gap_s = rel(start, "접근") - rel(start, "역량")
    assert at.metric[0].value == f"{acc:.1f}"
    assert at.metric[1].value == f"{comp:.1f}"
    assert at.metric[2].value == f"{acc - comp:.1f}점"
    assert at.metric[2].delta == f"{(acc - comp) - gap_s:+.1f}"


def test_원점수로_바꾸면_경고가_나온다():
    at = run_app(measure="원점수 (100점 만점)")
    assert any("활용 원점수는 2025년에" in w.value for w in at.warning)
    at = run_app(measure="원점수 (100점 만점)", years=(2021, 2023))  # 2024→2025가 없으면 경고 없음
    assert not any("활용 원점수는 2025년에" in w.value for w in at.warning)


def test_계층을_모두_해제해도_앱이_멈추지_않는다():
    at = run_app(groups=[])
    assert any("하나 이상 고르면" in i.value for i in at.info)
    assert len(at.metric) >= 3 + 4      # 다른 STEP의 숫자 카드도 그대로 나옴
    assert any(h.value == "UX 리서치 플래너: 누구를, 어떤 과업으로 조사할까?" for h in at.header)   # 끝까지 그려짐


@pytest.mark.parametrize("k", [1, 2, 3, 4, 5])
def test_계층_조합(k):
    for groups in combinations(OPTIONS, k):
        run_app(groups=list(groups))


@pytest.mark.parametrize("device", ["모바일", "PC"])
@pytest.mark.parametrize("target", OPTIONS)
def test_과업_격차_설명이_CSV와_같다(device, target):
    at = run_app(device=device, target3=target)
    w = DATA[(DATA["dataset"] == "이용능력") & (DATA["sector"] == device)].pivot_table(
        index="item", columns="group", values="value").drop("7개 항목 평균")
    gap = (w["일반국민"] - w[target]).sort_values(ascending=False)
    text = " ".join(m.value for m in at.markdown)
    assert f"**{gap.index[0]}** {gap.iloc[0]:.1f}%p로 가장 크고" in text
    assert f"**{gap.index[-1]}** {gap.iloc[-1]:.1f}%p로 가장 작습니다" in text


@pytest.mark.parametrize("split", ["연령", "월가구소득", "성별"])
def test_고령층_기준(split):
    at = run_app(split=split)
    comp = DATA[(DATA["dataset"] == "고령층내부") & (DATA["item"] == split) & (DATA["sector"] == "역량")]["value"]
    text = " ".join(m.value for m in at.markdown)
    assert f"**{comp.max() - comp.min():.1f}점**" in text


@pytest.mark.parametrize("target", OPTIONS)
def test_AI_숫자_카드가_CSV와_같다(target):
    at = run_app(target5=target)
    exp = DATA[DATA["dataset"] == "AI경험률"].set_index("group")["value"]
    values = [m.value for m in at.metric]
    assert f"{exp['일반국민']:.1f}%" in values and f"{exp[target]:.1f}%" in values


def test_AI_경험률_막대는_CSV_값이고_역량이_높은_계층부터다():
    at = run_app()
    assert any("역량이 일반국민에 가까운 계층도 AI 경험률은 크게 낮다" in m.value for m in at.markdown)
    label = [o for o in at.selectbox(key="table_choice").options if o.startswith("STEP 05 · AI 경험률")][0]
    at.selectbox(key="table_choice").select(label).run()
    shown = at.dataframe[-1].value
    exp = DATA[DATA["dataset"] == "AI경험률"].set_index("group")["value"]
    assert list(shown["group"]) == ["일반국민", "저소득층", "장애인", "농어민", "고령층"]   # 역량 94.1 > 77.0 > 72.4 > 56.2
    assert all(shown["AI 경험률"].iloc[i] == exp[g] for i, g in enumerate(shown["group"]))


def test_첫_화면에_정체성_문구와_STEP06_바로가기가_있다():
    at = run_app()
    html = " ".join(str(h.value) for h in at.get("html"))
    assert "공공데이터 기반 UX 리서치 계획 도구" in html
    # 다섯 질문에 한 문장씩 답한다(누가·언제·어떤 문제·보고서와 다른 점·무엇을 얻나)
    for q in ["누가 쓰나", "언제 쓰나", "어떤 문제를 푸나", "보고서와 다른 점", "무엇을 얻나"]:
        assert f"<dt>{q}</dt>" in html, q
    assert "조사 계획 만들기 → STEP 06" in html
    assert html.count('href="#step6"') >= 2          # 첫 줄 버튼 + 사용자 카드 아래 버튼
    assert any(h.value == "UX 리서치 플래너: 누구를, 어떤 과업으로 조사할까?" for h in at.header)


def test_화면에_영어_라벨이_없고_해석은_펼쳐보기에_있다():
    at = run_app()
    shown = " ".join([m.value for m in at.markdown] + [c.value for c in at.caption] + [h.value for h in at.header])
    for eng in ["Observed Evidence", "HCI Interpretation", "Design Hypothesis", "Problem Identification",
                "Task Analysis", "User Analysis", "User Diversity", "Future Evaluation", "Design Decision Support"]:
        assert eng not in shown, eng
    # AppTest는 아이콘이 붙은 펼쳐보기를 'status' 종류로 분류하므로 두 목록을 함께 봅니다.
    labels = [e.label for e in at.expander] + [s.label for s in at.status]
    assert labels.count("해석·가설·한계 보기") == 5                       # STEP 01–05
    assert "조사 정보와 읽는 법" in labels and "측정 지표와 연구 설계 보기" in labels
    assert any(l.startswith("활용 시나리오와 화면 시안 보기") for l in labels)


def test_사용자_카드는_핵심_1명과_보조_3명이다():
    at = run_app()
    text = " ".join(m.value for m in at.markdown)
    for role in ["UX 리서처", "UX/UI 디자이너", "IT·AI 서비스 기획자", "디지털 포용 정책 담당자"]:
        assert f"**{role}**" in text, role
    assert text.count(":gray[목적]") == 4 and text.count(":gray[얻는 결과]") == 4
    captions = [c.value for c in at.caption]
    assert captions.count("핵심 사용자") == 1 and captions.count("보조 사용자") == 3


def test_STEP03과_06에_우선순위_안내가_있다():
    at = run_app()
    note = "실제 개선 우선순위는 서비스와의 관련성, 이용 빈도, 실패했을 때의 위험도"
    assert any(note in i.value for i in at.info)          # STEP 03 (st.info)
    assert any(note in c.value for c in at.caption)       # STEP 06 (st.caption)


def test_AI_장벽_종류_문장은_CSV로_계산한_값이다():
    at = run_app()
    text = " ".join(m.value for m in at.markdown)
    r = DATA[DATA["dataset"] == "AI비이용이유"].pivot_table(index="item", columns="group", values="value")
    label = {"저소득층": "**저소득층은 비용·기기**", "고령층": "**고령층은 쓰는 법·어려움**"}
    for g in ["저소득층", "고령층"]:
        ex = (r[g] - r["일반국민"]).sort_values(ascending=False)
        ex = ex[ex > 0].head(2)
        expected = ", ".join(f"'{k}'(+{v:.1f}%p)" for k, v in ex.items())
        assert f"{label[g]}({expected})" in text
    # STEP 05 '관찰한 사실'의 첫 문장이 장벽 종류 비교로 시작한다
    obs5 = [m.value for m in at.markdown if m.value.startswith("**관찰한 사실**") and "AI 경험률" in m.value][0]
    assert obs5.split("\n\n", 1)[1].startswith("AI를 쓰지 않는 이유로 일반국민보다 더 많이 고른 것은 **저소득층은 비용·기기**")
    # 저소득층은 비용·기기, 고령층은 어려움·모름 (보고서 그림 7 기준 사실 확인)
    assert "'① 가격/요금이 비싸서'(+8.5%p)" in text and "'⑤ 이용방법이 어려워서'(+9.9%p)" in text


def test_STEP05_관찰한_사실에_고령층_최다_이유가_있고_시간_변화를_단정하지_않는다():
    r = DATA[DATA["dataset"] == "AI비이용이유"].pivot_table(index="item", columns="group", values="value")
    top = r["고령층"].idxmax()
    expected = f"고령층이 가장 많이 고른 이유는 '{top}' ({r.loc[top, '고령층']:.1f}%, 일반국민 {r.loc[top, '일반국민']:.1f}%)"
    for target in ["고령층", "저소득층"]:          # 비교 계층을 바꿔도 고령층 문장은 남는다
        at = run_app()
        at.selectbox(key="target5").select(target).run()
        obs5 = [m.value for m in at.markdown if m.value.startswith("**관찰한 사실**") and "AI 경험률" in m.value][0]
        assert expected in obs5 and "61.6%" in obs5
    text = " ".join(m.value for m in at.markdown)
    for phrase in ["다시 나타", "새로 생", "커졌", "다시 생"]:
        assert phrase not in text
    assert "2025년 기준 AI 이용에도 격차가 있" in text


def test_STEP06_요약_위에_흐름_한_줄이_있다():
    at = run_app()
    flows = [h.value for h in at.get("html") if "ba-flow" in h.value]
    assert flows and "공공데이터 → 문제 발견 → HCI 해석 → 설계 가설 → 사용자 테스트" in flows[0]


def test_표는_차트와_같은_데이터를_보여준다():
    at = run_app(device="PC", target3="장애인")
    at.selectbox(key="table_choice").select("STEP 03 · PC 과업 (일반국민·장애인)").run()
    shown = at.dataframe[-1].value
    exp = DATA[(DATA["dataset"] == "이용능력") & (DATA["sector"] == "PC")
               & DATA["group"].isin(["일반국민", "장애인"]) & (DATA["item"] != "7개 항목 평균")]
    assert len(shown) == len(exp) == 14
    assert sorted(shown["value"]) == sorted(exp["value"])


def test_빈_선택의_표는_안내를_보여준다():
    at = run_app(groups=[])
    label = [o for o in at.selectbox(key="table_choice").options if o.startswith("STEP 02")][0]
    at.selectbox(key="table_choice").select(label).run()
    assert any("해당하는 데이터가 없습니다" in i.value for i in at.info)


@pytest.mark.parametrize("service", ["모바일", "PC·웹", "AI"])
@pytest.mark.parametrize("who", ["고령층", "저소득층", "장애인", "농어민"])
def test_설계_의사결정_지원_모든_조합(service, who):
    """STEP 06 UX 리서치 플래너: 모든 조합에서 6개 섹션이 나오고, 표의 숫자는 CSV 값 그대로다."""
    at = run_app(dds_group=who, dds_service=service)
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    for title in ["1. 근거 데이터", "2. 참가자 모집 조건", "3. 우선 검토할 테스트 과업", "4. 인터뷰 질문",
                  "5. 설계 가설", "6. 측정 방법과 한계"]:
        assert f"##### {title}" in text, title
    assert ":orange-badge[설계 가설]" in text and ":blue-badge[데이터 사실]" in text
    # 표의 모든 숫자는 CSV 값 그대로여야 합니다(새 수치를 만들지 않음)
    shown = [d.value for d in at.dataframe if "지표" in d.value.columns][0]
    csv_values = set(DATA["value"].round(1)) | {100.0}
    assert set(shown[who].round(1)) <= csv_values and set(shown["일반국민"].round(1)) <= csv_values


def test_설계_문장은_데이터의_모든_항목에_있다():
    from design_guide import DIRECTIONS
    items = set(DATA[DATA["dataset"] == "이용능력"]["item"]) - {"7개 항목 평균"}
    items |= set(DATA[DATA["dataset"] == "AI비이용이유"]["item"])
    assert items <= set(DIRECTIONS), items - set(DIRECTIONS)
