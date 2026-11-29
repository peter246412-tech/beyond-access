"""
UX 리서치 플래너(STEP 06)의 계산을 맡습니다. 규칙과 문장은 research_rules.py에 있습니다.

build_plan(data, 집단, 서비스) → 6개 섹션의 조사 계획(dict)
to_markdown(plan)              → 같은 계획을 Markdown 조사 계획서 초안으로

화면과 내려받는 파일이 같은 build_plan 결과에서 나오므로 서로 다를 수 없습니다.
새 통계, 가중치, 점수는 만들지 않습니다. 쓰는 계산은 CSV 값의 '차이'와 '크기 순서'뿐입니다.
"""
import pandas as pd

import research_rules as R
from design_guide import DIRECTIONS, TASK_TYPES

SECTION_TITLES = ["1. 근거 데이터", "2. 참가자 모집 조건", "3. 우선 검토할 테스트 과업",
                  "4. 인터뷰 질문", "5. 설계 가설", "6. 측정 방법과 한계"]
FACT, PROPOSAL, HYPOTHESIS, MORE, LIMIT = "데이터 사실", "조사 제안", "설계 가설", "추가 조사 필요", "한계"


def f1(v):
    """숫자를 소수 첫째 자리로 씁니다(화면·CSV와 같은 형식)."""
    return f"{v:.1f}"


def entry(label, text, basis):
    """계획의 한 줄: 라벨 + 내용 + 근거(STEP, 지표, 수치)."""
    return {"label": label, "text": text, "basis": basis}


def _check_data(data, group, service):
    """계획에 꼭 필요한 값이 CSV에 있는지 확인합니다. 없으면 그 이유를 돌려줍니다."""
    missing = []
    rel = data[(data["dataset"] == "상대수준") & (data["year"] == 2025) & (data["sector"] == "역량")]
    if group not in set(rel["group"]):
        missing.append(f"2025년 {group} 역량(일반국민 = 100) 값이 없습니다.")
    spec = R.SERVICES[service]
    if spec["kind"] == "과업":
        dev = data[(data["dataset"] == "이용능력") & (data["sector"] == spec["sector"]) & (data["item"] != "7개 항목 평균")]
        for g in [group, "일반국민"]:
            n = dev[dev["group"] == g]["value"].notna().sum()
            if n < 7:
                missing.append(f"{spec['sector']} 7개 과업 중 {g} 값이 {n}개뿐입니다.")
    else:
        for ds, name in [("AI경험률", "AI 서비스 경험률"), ("AI비이용이유", "AI 미이용 이유")]:
            for g in [group, "일반국민"]:
                if data[(data["dataset"] == ds) & (data["group"] == g)]["value"].notna().sum() == 0:
                    missing.append(f"{g}의 {name} 값이 없습니다.")
    return missing


def task_focus(data, group, sector):
    """선택한 기기의 7개 과업에서 일반국민보다 낮은(격차 > 0) 과업을 격차가 큰 순서로 최대 3개."""
    dev = data[(data["dataset"] == "이용능력") & (data["sector"] == sector)]
    wide = dev.pivot_table(index="item", columns="group", values="value")
    avg = wide.loc["7개 항목 평균"]
    wide = wide.drop("7개 항목 평균")
    gap = (wide["일반국민"] - wide[group]).round(1)            # 화면과 같은 소수 첫째 자리로 맞춘 뒤 비교
    # 격차가 큰 순서, 격차가 같으면 집단의 '할 수 있다'가 더 낮은 과업이 먼저(research_rules.py 4번)
    order = pd.DataFrame({"gap": gap, "val": wide[group]}).sort_values(["gap", "val"], ascending=[False, True]).index
    gap = gap[order]
    focus = gap[gap > 0].head(R.N_TASKS)
    return wide, gap, focus, avg


def reason_focus(data, group):
    """AI 미이용 이유: 일반국민보다 더 많이 고른 이유(차이 > 0)를 차이 순으로 먼저, 모자라면 응답 비율 순으로 채웁니다.
    값: [(이유, 고른 까닭 '더 많이' 또는 '많이')]"""
    wide = data[data["dataset"] == "AI비이용이유"].pivot_table(index="item", columns="group", values="value")
    excess = (wide[group] - wide["일반국민"]).round(1)
    # 차이가 큰 순서, 차이가 같으면 그 집단이 더 많이 고른 이유가 먼저(research_rules.py 4번)
    order = pd.DataFrame({"ex": excess, "val": wide[group]}).sort_values(["ex", "val"], ascending=[False, False]).index
    excess = excess[order]
    picked = [(r, "더 많이") for r in excess[excess > 0].index[:R.N_TASKS]]
    for r in wide[group].sort_values(ascending=False).index:
        if len(picked) >= R.N_TASKS:
            break
        if r not in [p[0] for p in picked]:
            picked.append((r, "많이"))
    return wide, excess, picked


def need_sentence(wide, group):
    """'필요성 부족'의 순위와 값을 항상 사실대로 씁니다. 1위가 아니면 실제 1위를 먼저 씁니다."""
    rank = wide[group].rank(ascending=False, method="min").astype(int)
    gen_rank = wide["일반국민"].rank(ascending=False, method="min").astype(int)
    top = wide[group].idxmax()
    need_v, need_g = wide.loc[R.NEED, group], wide.loc[R.NEED, "일반국민"]
    gen_part = f"일반국민은 {gen_rank[R.NEED]}위, {f1(need_g)}%"
    if top == R.NEED:
        return (f"{group}의 AI 미이용 이유 1위는 '필요성 부족'({f1(need_v)}%)입니다({gen_part}).",
                rank[R.NEED])
    return (f"{group}의 AI 미이용 이유 1위는 '{R.SHORT[top]}'({f1(wide.loc[top, group])}%), "
            f"필요성 부족은 {rank[R.NEED]}위({f1(need_v)}%)입니다({gen_part}).", rank[R.NEED])


def build_plan(data, group, service):
    spec = R.SERVICES[service]
    kind = spec["kind"]
    plan = {"group": group, "service": service, "kind": kind, "sector": spec.get("sector"),
            "step": spec["step"], "source": spec["source"], "missing": _check_data(data, group, service),
            "sections": [], "focus": [], "table": pd.DataFrame()}
    if plan["missing"]:
        plan["status"] = MORE      # 데이터가 없으면 계획을 만들지 않습니다.
        return plan
    plan["status"] = "작성"

    rel = data[(data["dataset"] == "상대수준") & (data["year"] == 2025) & (data["sector"] == "역량")].set_index("group")["value"]
    comp = rel[group]
    s1, s2, s3, s4, s5, s6 = ([] for _ in range(6))
    rows = [("역량 수준 (일반국민 = 100)", comp, 100.0, "점", "STEP 02 · 보고서 표 4 (p.25)")]
    s1.append(entry(FACT, f"{group}의 다루는 능력(역량)은 일반국민을 100으로 둘 때 {f1(comp)}입니다. "
                          f"일반국민 수준의 {f1(comp)}%라는 뜻이며, 사람 수의 비율이 아닙니다.",
                    f"STEP 02, 역량 상대 수준(2025), {group} {f1(comp)} / 일반국민 100"))

    if kind == "과업":
        sector = spec["sector"]
        wide, gap, focus, avg = task_focus(data, group, sector)
        plan["focus"] = list(focus.index)
        rank = {t: list(gap.index).index(t) + 1 for t in gap.index}
        s1.append(entry(FACT, f"{sector} 7개 과업 평균 '할 수 있다'는 {group} {f1(avg[group])}%, "
                              f"일반국민 {f1(avg['일반국민'])}%입니다.",
                        f"STEP 03, {sector} 7개 항목 평균, {group} {f1(avg[group])}% / 일반국민 {f1(avg['일반국민'])}%"))
        rows.append((f"{sector} 7개 과업 평균 '할 수 있다'", avg[group], avg["일반국민"], "%", spec["source"]))
        if len(focus):
            listing = ", ".join(f"'{t}' {f1(g)}%p" for t, g in focus.items())
            s1.append(entry(FACT, f"일반국민보다 '할 수 있다'가 낮은 과업 중 격차가 큰 순서: {listing}.",
                            f"STEP 03, 과업별 '할 수 있다' 차이(일반국민 − {group})"))
        for t, g in focus.items():
            rows.append((f"과업: {t}", wide.loc[t, group], wide.loc[t, "일반국민"], "%", spec["source"]))

        def basis(t):
            return (f"STEP 03, '{t}' 할 수 있다, {group} {f1(wide.loc[t, group])}% / "
                    f"일반국민 {f1(wide.loc[t, '일반국민'])}% (격차 {f1(gap[t])}%p, 7개 중 {rank[t]}위)")

        # 2. 모집
        s2.append(entry(FACT, f"{group}: {R.GROUP_DEFINITIONS[group]}", R.DEFINITION_SOURCE))
        if len(focus):
            top = focus.index[0]
            s2.append(entry(PROPOSAL, f"{sector} 기기를 쓰는 {group} 중 '{top}' 과업을 할 수 있다고 답하지 않는 사람을 선별 질문으로 "
                                      "포함하고, 할 수 있는 사람도 비교를 위해 함께 모집합니다.", basis(top)))
        # 3. 테스트 과업
        for t in focus.index:
            s3.append(entry(PROPOSAL, f"'{t}' ({TASK_TYPES[t][0]}, 연구자 분류)", basis(t)))
        if len(focus) < R.N_TASKS:
            s3.append(entry(MORE, f"일반국민보다 '할 수 있다'가 낮은 {sector} 과업이 {len(focus)}개뿐이라, "
                                  f"나머지 {R.N_TASKS - len(focus)}개는 이 자료로 정할 근거가 없습니다.",
                            f"STEP 03, {sector} 7개 과업의 격차"))
        # 4. 인터뷰
        for t in focus.index:
            s4.append(entry(PROPOSAL, R.TASK_QUESTIONS[t], basis(t)))
        if len(focus):
            s4.append(entry(PROPOSAL, R.TASK_COMMON_QUESTION.format(task=focus.index[0]), basis(focus.index[0])))
        # 5. 가설
        for t in focus.index[:R.N_HYPOTHESES]:
            direction, theory, question = DIRECTIONS[t]
            s5.append(entry(HYPOTHESIS, R.HYPOTHESIS_TEMPLATE["과업"].format(direction=direction, item=t, question=question),
                            f"{basis(t)} · 이론 근거: {theory}"))
        # 6. 한계(조건부): 상위 과업 격차가 서로 비슷할 때
        if len(focus) >= 2 and focus.max() - focus.min() < R.CLOSE_GAP:
            s6_close = entry(LIMIT, f"상위 과업의 격차가 {', '.join(f1(g) + '%p' for g in focus)}로 서로 "
                                    f"{f1(R.CLOSE_GAP)}%p 안쪽이라, 순서보다 묶음으로 보세요.", f"STEP 03, {sector} 과업 격차")
        else:
            s6_close = None
    else:
        wide, excess, picked = reason_focus(data, group)
        plan["focus"] = [r for r, _ in picked]
        ai_exp = data[data["dataset"] == "AI경험률"].set_index("group")["value"]
        ai_learn = data[data["dataset"] == "AI역량"].set_index("group")["value"]
        need_text, _ = need_sentence(wide, group)
        rank = wide[group].rank(ascending=False, method="min").astype(int)
        s1.append(entry(FACT, f"AI 서비스를 써 본 적이 있는 비율은 {group} {f1(ai_exp[group])}%, 일반국민 {f1(ai_exp['일반국민'])}%입니다.",
                        f"STEP 05, AI 서비스 경험률, {group} {f1(ai_exp[group])}% / 일반국민 {f1(ai_exp['일반국민'])}%"))
        s1.append(entry(FACT, f"'새로운 AI 앱·제품을 배우는 것이 어렵지 않다'는 {group} {f1(ai_learn[group])}%, "
                              f"일반국민 {f1(ai_learn['일반국민'])}%입니다.",
                        f"STEP 05, AI 역량 문항 ⑤, {group} {f1(ai_learn[group])}% / 일반국민 {f1(ai_learn['일반국민'])}%"))
        s1.append(entry(FACT, need_text, f"STEP 05, AI 미이용 이유(비이용자 중, 복수응답), 필요성 부족 {group} "
                                         f"{f1(wide.loc[R.NEED, group])}% / 일반국민 {f1(wide.loc[R.NEED, '일반국민'])}%"))
        more = excess[excess > 0]
        if len(more):
            listing = ", ".join(f"'{R.SHORT[r]}' +{f1(d)}%p" for r, d in more.items())
            s1.append(entry(FACT, f"일반국민보다 더 많이 고른 이유: {listing}.",
                            f"STEP 05, 미이용 이유 차이({group} − 일반국민)"))
        rows += [("AI 서비스 경험률", ai_exp[group], ai_exp["일반국민"], "%", "STEP 05 · 부록1 그림 1 (p.293)"),
                 ("'새 AI 앱·제품을 배우는 것이 어렵지 않다'", ai_learn[group], ai_learn["일반국민"], "%",
                  "STEP 05 · 부록1 그림 3 (p.295)")]
        for r in dict.fromkeys(plan["focus"] + [R.NEED]):
            rows.append((f"미이용 이유: {r}", wide.loc[r, group], wide.loc[r, "일반국민"], "% (비이용자 중)",
                         "STEP 05 · 부록1 그림 7 (p.299)"))

        def fill_tag(r, why):
            """'순위로 채움' 항목 표시: 일반국민보다 많이 고르지 않았지만 그 집단 안 순위로 넣은 이유."""
            if why == "더 많이":
                return ""
            compare = "일반국민과 같음" if excess[r] == 0 else "일반국민보다 적게 고름"
            return f"[{compare} · {group} 안 {rank[r]}위로 포함] "

        def basis(r, why="더 많이"):
            if why == "더 많이":
                tail = f"일반국민보다 {f1(excess[r])}%p 더 많음"
            elif excess[r] == 0:
                tail = f"일반국민과 같음, {group} 안 {rank[r]}위로 포함"
            else:
                tail = f"일반국민보다 {f1(-excess[r])}%p 적게 고름, {group} 안 {rank[r]}위로 포함"
            return (f"STEP 05, 미이용 이유 '{R.SHORT[r]}', {group} {f1(wide.loc[r, group])}% / "
                    f"일반국민 {f1(wide.loc[r, '일반국민'])}% ({tail})")

        # 2. 모집
        s2.append(entry(FACT, f"{group}: {R.GROUP_DEFINITIONS[group]}", R.DEFINITION_SOURCE))
        s2.append(entry(PROPOSAL, "AI 서비스를 써 본 적 없는 사람을 중심으로 모집하고, 써 본 사람도 비교를 위해 일부 포함합니다.",
                        f"STEP 05, AI 서비스 경험률, {group} {f1(ai_exp[group])}% / 일반국민 {f1(ai_exp['일반국민'])}%"))
        names = "', '".join(R.SHORT[r] for r, _ in picked)
        s2.append(entry(PROPOSAL, f"선별 질문으로 미이용 이유를 물어, 다음 이유를 고른 사람이 고루 들어오게 합니다: '{names}'.",
                        f"STEP 05, {group}의 미이용 이유 (아래 3번의 근거와 같음)"))
        # 3. 테스트 과업
        for r, why in picked:
            s3.append(entry(PROPOSAL, fill_tag(r, why) + R.AI_TEST_TASKS[r], basis(r, why)))
        # 4. 인터뷰: 고른 이유마다 하나 + '필요성 부족'은 항상
        for r, why in picked:
            s4.append(entry(PROPOSAL, fill_tag(r, why) + R.REASON_QUESTIONS[r], basis(r, why)))
        if R.NEED not in plan["focus"]:
            s4.append(entry(PROPOSAL, R.REASON_QUESTIONS[R.NEED],
                            f"STEP 05, 미이용 이유 '필요성 부족', {group} {f1(wide.loc[R.NEED, group])}% "
                            f"({group}에서 {rank[R.NEED]}위) / 일반국민 {f1(wide.loc[R.NEED, '일반국민'])}%"))
        # 5. 가설
        for r, why in picked[:R.N_HYPOTHESES]:
            direction, theory, question = DIRECTIONS[r]
            s5.append(entry(HYPOTHESIS, fill_tag(r, why) + R.HYPOTHESIS_TEMPLATE["AI"].format(direction=direction, short=R.SHORT[r],
                                                                           question=question),
                            f"{basis(r, why)} · 이론 근거: {theory}"))
        s6_close = None

    # 2. 모집: 집단 안을 나눈 자료
    if group == "고령층":
        sub = data[(data["dataset"] == "고령층내부") & (data["sector"] == "역량")]
        for split in R.SUBGROUP_SPLITS:
            v = sub[sub["item"] == split].set_index("group")["value"]
            s2.append(entry(PROPOSAL, f"{split}별 역량이 가장 낮은 '{v.idxmin()}'({f1(v.min())})과 가장 높은 "
                                      f"'{v.idxmax()}'({f1(v.max())})을 모두 포함하도록 할당합니다.",
                            f"STEP 04, 고령층 {split}별 역량(일반국민 = 100), {v.idxmin()} {f1(v.min())} / "
                            f"{v.idxmax()} {f1(v.max())}"))
    else:
        s2.append(entry(MORE, f"{group} 안을 나눈 자료(예: 연령·장애 유형·소득)는 이 프로젝트 자료에 없어, "
                              "모집 할당 기준은 추가 조사가 필요합니다.",
                        "자료 범위: 집단 내부 자료는 고령층만 있음 (STEP 04)"))

    # 6. 측정과 한계
    s6.append(entry(PROPOSAL, "측정: " + ", ".join(R.MEASURES), "STEP 07, 후속 검증 측정 지표"))
    for text, src in R.LIMITS + [R.LIMITS_BY_KIND[kind]]:
        s6.append(entry(LIMIT, text, src))
    if "note" in spec:
        s6.append(entry(LIMIT, spec["note"], spec["source"]))
    if s6_close:
        s6.append(s6_close)

    plan["sections"] = [{"title": t, "items": items} for t, items in zip(SECTION_TITLES, [s1, s2, s3, s4, s5, s6])]
    table = pd.DataFrame(rows, columns=["지표", group, "일반국민", "단위", "근거"])
    table.insert(3, "차이", (table[group] - table["일반국민"]).round(1))
    plan["table"] = table
    return plan


def escape(text):
    """Markdown에서 물결표(~) 두 개가 취소선이 되는 것을 막습니다(예: '55~59세 … 100~199만원')."""
    return text.replace("~", "\\~")


def to_markdown(plan):
    """조사 계획서 초안(.md). 6개 섹션 + 선택 조건 + 데이터 출처 + 해석 한계(6번 섹션)."""
    g, s = plan["group"], plan["service"]
    out = [f"# UX 리서치 계획서 초안: {g} × {s}", "",
           f"- 선택 조건: 대상 집단 **{g}** · 서비스 유형 **{s}**",
           f"- 데이터 출처: {R.SOURCE}",
           f"- 이 조합의 근거 자료: {plan['source']}",
           "- 라벨: [데이터 사실] 조사 데이터의 값 · [조사 제안] 데이터를 보고 제안하는 조사 방법 · "
           "[설계 가설] 검증되지 않은 가설 · [추가 조사 필요] 이 자료로는 정할 수 없음",
           "- 이 문서는 Beyond Access 대시보드가 CSV 값과 정해진 문장 틀로 만든 초안입니다. 점수·가중치는 쓰지 않았습니다.", ""]
    if plan["status"] == MORE:
        out += ["## 추가 조사 필요", "", "이 조합은 계획을 만들 데이터가 부족합니다.", ""]
        out += [f"- {m}" for m in plan["missing"]]
        return escape("\n".join(out)) + "\n"
    for sec in plan["sections"]:
        out += [f"## {sec['title']}", ""]
        if sec["title"].startswith("1.") and not plan["table"].empty:
            t = plan["table"]
            out += ["| " + " | ".join(t.columns) + " |", "|" + "---|" * len(t.columns)]
            out += ["| " + " | ".join((f"{v:+.1f}" if c == "차이" else f1(v)) if isinstance(v, float) else str(v)
                                      for c, v in zip(t.columns, r)) + " |"
                    for r in t.itertuples(index=False)]
            out += [""]
        for it in sec["items"]:
            out += [f"- **[{it['label']}]** {it['text']}  ", f"  근거: {it['basis']}"]
        out += [""]
    out += ["## 데이터 출처", "", f"- {R.SOURCE}", f"- 집단 정의: {R.DEFINITION_SOURCE}",
            f"- 대시보드: https://beyond-access.streamlit.app/", ""]
    return escape("\n".join(out)) + "\n"
