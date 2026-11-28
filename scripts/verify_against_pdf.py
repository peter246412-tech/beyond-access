"""
원본 보고서 PDF와 분석용 CSV를 자동으로 대조하는 검증 스크립트 (개발용, 배포에는 쓰지 않음)

준비: NIA 자료실에서 「2025 디지털정보격차 실태조사 보고서」 PDF를 내려받습니다.
      https://www.nia.or.kr/site/nia_kor/ex/bbs/View.do?bcIdx=29168&cbIdx=81623&parentSeq=29168
실행: python -m pip install pymupdf
      python scripts/verify_against_pdf.py 보고서.pdf

방법: PDF의 텍스트 표(p.21~31, p.84)에서 '집단 이름' 다음에 나오는 숫자들이
      CSV의 같은 집단 값과 같은 순서로 그대로 있는지 확인합니다.
      그림으로만 있는 부록1(AI, p.293~299)은 텍스트가 없어 이 스크립트로 확인할 수 없고,
      페이지 이미지를 눈으로 대조했습니다(docs/01_데이터_출처_검증기록.md).
"""
import re
import sys
from pathlib import Path

import fitz  # PyMuPDF
import pandas as pd

OFFSET = 25  # PDF 쪽 번호 = 보고서에 인쇄된 쪽수 + 25
CSV = Path(__file__).parent.parent / "data" / "digital_divide_2025.csv"


def lines(doc, page):
    return [x.strip() for x in doc[page + OFFSET].get_text().splitlines() if x.strip()]


def found(doc, page, label, nums):
    """label 줄 바로 다음에 nums가 같은 순서로 나오는 곳이 있으면 True"""
    tok = lines(doc, page)
    want = [f"{v:.1f}" for v in nums]
    for i, x in enumerate(tok):
        if x == label:
            got = [f"{float(y):.1f}" for y in tok[i + 1:i + 1 + len(want)] if re.fullmatch(r"-?\d+(\.\d+)?", y)]
            if got == want:
                return True
    return False


def main(pdf_path):
    doc = fitz.open(pdf_path)
    df = pd.read_csv(CSV)
    label = {"4대 계층 평균": "평균", "55~59세": "50대", "고령층 전체": "고령층 전체",
             "100~199만원": "100-199만원", "200~299만원": "200-299만원", "300~399만원": "300-399만원"}
    results = []
    for (ds, sec, grp), g in df[df["dataset"].isin(["상대수준", "원점수"])].groupby(["dataset", "sector", "group"]):
        g = g.sort_values("year")
        results.append((ds, sec, grp, found(doc, int(g["page"].iloc[0]), label.get(grp, grp), g["value"].tolist())))
    for (sec, grp), g in df[df["dataset"] == "이용능력"].groupby(["sector", "group"]):
        results.append(("이용능력", sec, grp, found(doc, 31, label.get(grp, grp), g["value"].tolist())))
    for (item, grp), g in df[df["dataset"] == "고령층내부"].groupby(["item", "group"]):
        vals = g.set_index("sector").loc[["종합", "접근", "역량", "활용"], "value"].tolist()
        results.append(("고령층내부", item, grp, found(doc, 84, label.get(grp, grp), vals)))
    res = pd.DataFrame(results, columns=["dataset", "sector/item", "group", "일치"])
    print(res.to_string())
    print(f"\n일치 {res['일치'].sum()} / {len(res)}")


if __name__ == "__main__":
    main(sys.argv[1])
