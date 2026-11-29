"""
STEP 06 UX 리서치 플래너 테스트 (4개 집단 × 3개 서비스 = 12개 조합 전부)
실행: python -m pytest tests -q

확인하는 것
1. 테스트 과업·미이용 이유가 CSV로 따로 계산한 결과와 같다(수치까지).
2. 모든 항목에 라벨과 '근거: STEP, 지표, 수치'가 있다.
3. 화면·파일의 숫자는 CSV 값 또는 두 CSV 값의 차이뿐이다(새 수치·가중치 없음).
4. 근거 차트는 STEP 03·05 차트를 선택한 집단·기기로 다시 그린 것이다.
5. 내려받는 파일(brief_{집단}_{서비스}.md)은 화면과 같은 계획이다.
6. 서비스와 무관한 과업이 없다.
7. AI를 고르면 '필요성 부족'의 순위와 값을 항상 사실대로 보여 준다(장애인은 1위가 아님).
8. 데이터가 없거나 부족하면 계획을 만들지 않고 '추가 조사 필요'를 표시한다.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest
import streamlit.testing.v1.app_test as app_test_module
from streamlit.runtime.memory_media_file_storage import MemoryMediaFileStorage

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import planner as P                       # noqa: E402
import research_rules as R                # noqa: E402
from design_guide import DIRECTIONS       # noqa: E402

APP = str(ROOT / "app.py")
DATA = pd.read_csv(ROOT / "data" / "digital_divide_2025.csv")
COMBOS = [(g, s) for g in R.GROUPS for s in R.SERVICES]
TASKS = {sec: set(DATA[(DATA["dataset"] == "이용능력") & (DATA["sector"] == sec)]["item"]) - {"7개 항목 평균"}
         for sec in ["모바일", "PC"]}
REASONS = set(DATA[DATA["dataset"] == "AI비이용이유"]["item"])


class KeepStorage(MemoryMediaFileStorage):
    """AppTest가 만든 내려받기 파일을 테스트에서 읽을 수 있게 저장소를 붙잡아 둡니다."""
    last = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        KeepStorage.last = self


@pytest.fixture(scope="module")
def apps():
    """12개 조합마다 앱을 한 번씩 실행해 (AppTest, 내려받기 파일)을 모아 둡니다."""
    original = app_test_module.MemoryMediaFileStorage
    app_test_module.MemoryMediaFileStorage = KeepStorage
    out = {}
    try:
        for g, s in COMBOS:
            at = app_test_module.AppTest.from_file(APP, default_timeout=60)
            at.session_state["dds_group"], at.session_state["dds_service"] = g, s
            at.run()
            assert not at.exception, at.exception
            button = [b for b in at.get("download_button") if "brief_download" in b.proto.id][0]
            out[(g, s)] = (at, KeepStorage.last.get_file(button.proto.url.rsplit("/", 1)[1]))
    finally:
        app_test_module.MemoryMediaFileStorage = original
    return out


def expected_focus(group, service):
    """planner.py와 따로, CSV에서 직접 테스트 과업(또는 미이용 이유)을 계산합니다."""
    spec = R.SERVICES[service]
    if spec["kind"] == "과업":
        w = DATA[(DATA["dataset"] == "이용능력") & (DATA["sector"] == spec["sector"])].pivot_table(
            index="item", columns="group", values="value").drop("7개 항목 평균")
        gap = (w["일반국민"] - w[group]).round(1)
        # 동점은 집단 값이 더 낮은 과업이 먼저 (파이썬 정렬 키로 따로 구현)
        order = sorted(gap.index, key=lambda t: (-gap[t], w.loc[t, group]))
        return [t for t in order if gap[t] > 0][:3], w
    w = DATA[DATA["dataset"] == "AI비이용이유"].pivot_table(index="item", columns="group", values="value")
    ex = (w[group] - w["일반국민"]).round(1)
    order = sorted(ex.index, key=lambda r: (-ex[r], -w.loc[r, group]))   # 동점은 더 많이 고른 이유가 먼저
    picked = [r for r in order if ex[r] > 0][:3]
    for r in w[group].sort_values(ascending=False).index:
        if len(picked) < 3 and r not in picked:
            picked.append(r)
    return picked, w


def items_of(plan, n):
    return plan["sections"][n - 1]["items"]


# ── 1. 계산 결과가 CSV와 같다 ─────────────────────────────────────
@pytest.mark.parametrize("group,service", COMBOS)
def test_테스트_과업은_CSV로_계산한_순서와_값이다(group, service):
    plan = P.build_plan(DATA, group, service)
    focus, w = expected_focus(group, service)
    assert plan["status"] == "작성" and plan["focus"] == focus
    s3 = " ".join(i["text"] + " " + i["basis"] for i in items_of(plan, 3))
    for item in focus:
        shown = f"{group} {w.loc[item, group]:.1f}% / 일반국민 {w.loc[item, '일반국민']:.1f}%"
        assert shown in s3, shown
        assert (f"'{item}'" if R.SERVICES[service]["kind"] == "과업" else R.AI_TEST_TASKS[item]) in s3


# ── 2. 라벨과 근거 ─────────────────────────────────────────────────
@pytest.mark.parametrize("group,service", COMBOS)
def test_모든_항목에_라벨과_근거가_있다(group, service, apps):
    plan = P.build_plan(DATA, group, service)
    items = [i for sec in plan["sections"] for i in sec["items"]]
    assert {i["label"] for i in items} <= {P.FACT, P.PROPOSAL, P.HYPOTHESIS, P.MORE, P.LIMIT}
    for i in items:
        assert i["basis"].strip(), i
        if i["label"] in (P.FACT, P.PROPOSAL, P.HYPOTHESIS):
            assert re.search(r"STEP 0\d|보고서", i["basis"]), i
    # 설계 가설은 '~일 수 있다. 확인 방법:' 형식이고 1~2개
    hyps = items_of(plan, 5)
    assert 1 <= len(hyps) <= 2 and all("수 있다. 확인 방법:" in h["text"] for h in hyps)
    assert 3 <= len(items_of(plan, 4)) <= 5                       # 인터뷰 질문 3~5개
    # 화면에도 항목마다 '근거:' 줄이 하나씩 있다
    at, _ = apps[(group, service)]
    assert sum(c.value.startswith("근거: ") for c in at.caption) == len(items)


# ── 3. 새 수치를 만들지 않는다 ─────────────────────────────────────
def allowed_numbers():
    vals = set(DATA["value"].round(1))
    # 상대수준은 일반국민 = 100이 기준이라 CSV에 일반국민 행이 없습니다 → 100과의 차이도 허용
    diffs = {round(100 - v, 1) for v in DATA[DATA["dataset"] == "상대수준"]["value"]}
    for _, g in DATA.groupby(["dataset", "year", "sector", "item"], dropna=False):
        v = g["value"].tolist()
        diffs |= {round(abs(a - b), 1) for a in v for b in v}
    text = " ".join([str(x) for x in DIRECTIONS.values()] + [R.SOURCE, R.DEFINITION_SOURCE])
    consts = {float(x) for x in re.findall(r"\d+\.\d+", text)} | {100.0, R.CLOSE_GAP}
    return vals | diffs | consts


@pytest.mark.parametrize("group,service", COMBOS)
def test_계획의_숫자는_CSV_값이나_그_차이뿐이다(group, service, apps):
    _, f = apps[(group, service)]
    numbers = {round(float(x), 1) for x in re.findall(r"(?<![\d.])\d+\.\d+", f.content.decode("utf-8"))}
    assert numbers <= allowed_numbers(), numbers - allowed_numbers()


# ── 4. 차트는 선택 조건으로 다시 그린 기존 차트 ──────────────────────
@pytest.mark.parametrize("group,service", COMBOS)
def test_근거_차트는_선택한_집단과_기기로_다시_그린다(group, service, apps):
    at, _ = apps[(group, service)]
    spec = json.loads(at.get("plotly_chart")[-1].proto.spec)        # STEP 06의 차트(마지막 차트)
    assert {t["name"] for t in spec["data"]} == {group, "일반국민"}
    cats = {re.sub(r"<[^>]+>", "", c) for c in spec["data"][0]["y"]}
    if R.SERVICES[service]["kind"] == "과업":
        names = {c.split(" · ")[0] for c in cats}                  # 과업 이름 + 유형 · 격차
        names = {n for n in TASKS[R.SERVICES[service]["sector"]] if any(c.startswith(n) for c in cats)}
        assert names == TASKS[R.SERVICES[service]["sector"]] and len(cats) == 7
    else:
        rank = int(DATA[DATA["dataset"] == "AI비이용이유"].pivot_table(index="item", columns="group", values="value")[group]
                   .rank(ascending=False, method="min")[R.NEED])
        assert f"<b>{R.NEED} · {group} {rank}위</b>" in spec["data"][0]["y"]   # 필요성 부족은 굵게 + 순위
        assert {c.split(" · ")[0] for c in cats} == REASONS


# ── 5. 내려받기 ────────────────────────────────────────────────────
@pytest.mark.parametrize("group,service", COMBOS)
def test_내려받는_파일은_화면과_같은_계획이다(group, service, apps):
    at, f = apps[(group, service)]
    brief = P.to_markdown(P.build_plan(DATA, group, service))
    assert f.filename == f"brief_{group}_{service}.md"
    assert f.content.decode("utf-8") == brief
    assert any(m.value.strip() == brief.strip() for m in at.markdown)   # 미리보기 = 파일 내용(끝 줄바꿈 제외)
    for must in [f"대상 집단 **{group}** · 서비스 유형 **{service}**", "국가승인통계 제120017호",
                 "## 1. 근거 데이터", "## 6. 측정 방법과 한계", "## 데이터 출처", "근거: "]:
        assert must in brief, must


# ── 6. 서비스와 무관한 과업이 없다 ───────────────────────────────────
@pytest.mark.parametrize("group,service", COMBOS)
def test_서비스와_무관한_과업이_없다(group, service):
    plan = P.build_plan(DATA, group, service)
    s3 = " ".join(i["text"] for i in items_of(plan, 3))
    spec = R.SERVICES[service]
    if spec["kind"] == "과업":
        assert set(plan["focus"]) <= TASKS[spec["sector"]]
        other = TASKS["PC" if spec["sector"] == "모바일" else "모바일"] - TASKS[spec["sector"]]
        assert not any(f"'{t}'" in s3 for t in other)
        assert not any(r in s3 for r in REASONS)
    else:
        assert set(plan["focus"]) <= REASONS
        assert not any(f"'{t}'" in s3 for t in TASKS["모바일"] | TASKS["PC"])


# ── 7. AI: '필요성 부족'의 순위와 값 ─────────────────────────────────
@pytest.mark.parametrize("group", R.GROUPS)
def test_AI는_필요성_부족_순위와_값을_항상_보여준다(group, apps):
    w = DATA[DATA["dataset"] == "AI비이용이유"].pivot_table(index="item", columns="group", values="value")
    rank = int(w[group].rank(ascending=False, method="min")[R.NEED])
    plan = P.build_plan(DATA, group, "AI")
    facts = " ".join(i["text"] for i in items_of(plan, 1))
    if rank == 1:
        assert f"1위는 '필요성 부족'({w.loc[R.NEED, group]:.1f}%)" in facts
    else:
        top = w[group].idxmax()
        assert (f"1위는 '{R.SHORT[top]}'({w.loc[top, group]:.1f}%), "
                f"필요성 부족은 {rank}위({w.loc[R.NEED, group]:.1f}%)") in facts
    assert R.REASON_QUESTIONS[R.NEED] in " ".join(i["text"] for i in items_of(plan, 4))   # 질문에도 항상 포함
    at, f = apps[(group, "AI")]
    assert "필요성 부족" in f.content.decode("utf-8")


def test_장애인은_1위가_잘_몰라서이고_필요성_부족은_3위다():
    facts = " ".join(i["text"] for i in items_of(P.build_plan(DATA, "장애인", "AI"), 1))
    assert "1위는 '잘 몰라서'(48.4%), 필요성 부족은 3위(42.3%)" in facts


@pytest.mark.parametrize("group", R.GROUPS)
def test_순위로_채운_이유는_일반국민보다_적게_고름을_표시한다(group, apps):
    w = DATA[DATA["dataset"] == "AI비이용이유"].pivot_table(index="item", columns="group", values="value")
    ex = (w[group] - w["일반국민"]).round(1)
    rank = w[group].rank(ascending=False, method="min").astype(int)
    plan = P.build_plan(DATA, group, "AI")
    for n, source in [(3, R.AI_TEST_TASKS), (4, R.REASON_QUESTIONS)]:
        for item in plan["focus"]:
            line = [i for i in items_of(plan, n) if source[item] in i["text"]][0]
            tag = f"[일반국민보다 적게 고름 · {group} 안 {rank[item]}위로 포함]"
            if ex[item] > 0:                                    # 더 많이 고른 이유: 표시 없음
                assert "포함]" not in line["text"] and "더 많음" in line["basis"]
            else:                                               # 순위로 채운 이유: 본문 앞 표시 + 근거에 차이
                assert line["text"].startswith(tag) and f"{-ex[item]:.1f}%p 적게 고름" in line["basis"]
    _, f = apps[(group, "AI")]
    assert f.content.decode("utf-8").count("적게 고름 · ") == sum(
        ex[r] <= 0 for r in plan["focus"]) * 2 + sum(ex[r] <= 0 for r in plan["focus"][:2])   # 과업·질문 + 가설


def test_집단별로_다른_장벽에_맞춰_과업이_달라진다():
    elder = P.build_plan(DATA, "고령층", "AI")["focus"][:2]
    low = P.build_plan(DATA, "저소득층", "AI")["focus"][:2]
    assert elder == ["⑤ 이용방법이 어려워서", "② 아직 AI에 대해 잘 몰라서"]
    assert low == ["① 가격/요금이 비싸서", "③ 이용할 기기/제품이 없어서"]


def test_모든_집단에서_필요성_부족이_1위라는_문장이_없다(apps):
    pattern = re.compile(r"(모든|전체|모두|네|4개)[^.\n]{0,20}(집단|계층)[^.\n]{0,40}필요성[^.\n]{0,30}(1위|가장 많)")
    files = [ROOT / n for n in ["app.py", "planner.py", "research_rules.py", "design_guide.py", "README.md"]]
    files += sorted((ROOT / "docs").glob("*.md"))
    for p in files:
        assert not pattern.search(p.read_text(encoding="utf-8")), p.name
    for at, f in apps.values():
        assert not pattern.search(f.content.decode("utf-8"))


# ── 8. 데이터가 없거나 부족할 때 ─────────────────────────────────────
@pytest.mark.parametrize("group,service,drop", [
    ("장애인", "모바일", (DATA["dataset"] == "이용능력") & (DATA["sector"] == "모바일") & (DATA["group"] == "장애인")),
    ("농어민", "AI", (DATA["dataset"] == "AI비이용이유") & (DATA["group"] == "농어민")),
    ("고령층", "PC·웹", (DATA["dataset"] == "상대수준") & (DATA["group"] == "고령층")),
])
def test_데이터가_없으면_계획을_만들지_않고_추가_조사_필요를_표시한다(group, service, drop):
    plan = P.build_plan(DATA[~drop], group, service)
    assert plan["status"] == P.MORE and plan["sections"] == [] and plan["missing"]
    md = P.to_markdown(plan)
    assert "## 추가 조사 필요" in md and plan["missing"][0] in md.replace("\\~", "~")
    assert "## 3. 우선 검토할 테스트 과업" not in md


def test_격차가_있는_과업이_3개보다_적으면_모자란_만큼_추가_조사_필요():
    d = DATA.copy()
    sel = (d["dataset"] == "이용능력") & (d["sector"] == "모바일")
    gen = d[sel & (d["group"] == "일반국민")].set_index("item")["value"]
    keep = "파일을 컴퓨터로 이동"                          # 이 과업만 일반국민보다 낮게 둡니다
    mask = sel & (d["group"] == "저소득층") & (d["item"] != keep) & (d["item"] != "7개 항목 평균")
    d.loc[mask, "value"] = d.loc[mask, "item"].map(gen) + 1
    plan = P.build_plan(d, "저소득층", "모바일")
    assert plan["focus"] == [keep]
    more = [i for i in items_of(plan, 3) if i["label"] == P.MORE]
    assert len(more) == 1 and "나머지 2개" in more[0]["text"]


@pytest.mark.parametrize("group", R.GROUPS)
def test_집단_안의_할당은_고령층만_데이터로_제안한다(group):
    s2 = items_of(P.build_plan(DATA, group, "모바일"), 2)
    if group == "고령층":
        assert any("70대 이상" in i["text"] and "29.4" in i["text"] for i in s2)
        assert any("100~199만원" in i["text"] and "22.4" in i["text"] for i in s2)
    else:
        assert any(i["label"] == P.MORE for i in s2)
    assert s2[0]["label"] == P.FACT and R.GROUP_DEFINITIONS[group] in s2[0]["text"]
