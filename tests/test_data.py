"""
데이터 검산 테스트 (pytest)
보고서에 공표된 계산 규칙으로 옮겨 적은 수치가 맞는지 확인합니다.
실행: python -m pytest tests -q
"""
from pathlib import Path
import pandas as pd
import pytest

DATA = Path(__file__).parent.parent / "data" / "digital_divide_2025.csv"
df = pd.read_csv(DATA)


def test_모든_행에_출처와_단위가_있다():
    for col in ["value", "unit", "base", "source", "page"]:
        assert df[col].notna().all(), f"{col} 열에 빈 값이 있습니다"


def test_종합은_접근_역량_활용의_가중합이다():
    # 보고서 p.20 산출방식: 종합 = 접근×0.2 + 역량×0.4 + 활용×0.4
    # 4대 계층(표 2~5)과 '고령층 전체'에서만 성립합니다.
    # 고령층 내부 세부 집단(연령·소득별)은 최대 3.3점 어긋나므로(원문 대조 결과 옮겨 적기 오류 아님)
    # 앱에서는 세부 집단의 '종합'을 쓰지 않습니다. → docs/작업기록.md 참고
    elder_total = (df["dataset"] == "고령층내부") & (df["group"] == "고령층 전체")
    for part in [df[df["dataset"] == "상대수준"], df[elder_total]]:
        wide = part.pivot_table(index=["year", "group"], columns="sector", values="value")
        calc = wide["접근"] * 0.2 + wide["역량"] * 0.4 + wide["활용"] * 0.4
        diff = (calc - wide["종합"]).abs()
        assert diff.max() <= 0.15, f"최대 차이 {diff.max():.2f}"


def test_7개_항목_평균이_맞다():
    part = df[df["dataset"] == "이용능력"]
    for (device, group), g in part.groupby(["sector", "group"]):
        items = g[g["item"] != "7개 항목 평균"]["value"]
        reported = g[g["item"] == "7개 항목 평균"]["value"].iloc[0]
        assert len(items) == 7
        assert abs(items.mean() - reported) <= 0.1, f"{device}/{group}"


@pytest.mark.parametrize("dataset,year,group,sector,expected", [
    ("상대수준", 2025, "4대 계층 평균", "종합", 77.9),   # 보고서 p.21 본문
    ("상대수준", 2025, "4대 계층 평균", "접근", 96.6),
    ("상대수준", 2025, "4대 계층 평균", "역량", 65.9),
    ("상대수준", 2025, "고령층", "역량", 56.2),          # p.25 본문
    ("원점수", 2025, "일반국민", "역량", 65.4),
    ("AI경험률", 2025, "일반국민", "AI", 59.4),         # p.293 본문
    ("AI경험률", 2025, "고령층", "AI", 30.2),
])
def test_보고서_본문의_핵심_수치와_같다(dataset, year, group, sector, expected):
    row = df[(df["dataset"] == dataset) & (df["year"] == year)
             & (df["group"] == group) & (df["sector"] == sector)]
    assert row["value"].iloc[0] == expected


def test_AI_비이용이유_고령층_수치가_본문과_같다():
    # p.299 본문: 고령층 ② 60.9%, ⑤ 47.4%, ⑥ 19.8%
    part = df[(df["dataset"] == "AI비이용이유") & (df["group"] == "고령층")]
    v = dict(zip(part["item"], part["value"]))
    assert v["② 아직 AI에 대해 잘 몰라서"] == 60.9
    assert v["⑤ 이용방법이 어려워서"] == 47.4
    assert v["⑥ 기술에 대한 거부감이 있어서"] == 19.8
