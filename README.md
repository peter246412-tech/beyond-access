# Beyond Access — 기술은 왜 인간에게 적응을 요구하는가?

**접근 이후에 남는 격차: 2025 디지털정보격차 실태조사로 본 기술 적응 비용**

2026-2 산업데이터시각화 개인 프로젝트 · 송진우

## 핵심 질문
기기와 인터넷에 대한 접근이 일반국민 수준에 가까워진 지금, 사용 역량의 격차는 줄고 있는가? 그리고 그 격차는 어떤 일에서 크게 나타나는가?

## 데이터
- 과학기술정보통신부·한국지능정보사회진흥원(NIA), 「2025 디지털정보격차 실태조사 보고서」(2026.3 공표, 국가승인통계 제120017호)
- https://www.nia.or.kr/site/nia_kor/ex/bbs/View.do?bcIdx=29168&cbIdx=81623&parentSeq=29168
- 보고서 표·그림의 공표값만 사용합니다. 모든 행에 단위·대상·표 번호·쪽수가 있습니다 → `docs/01_데이터_출처_검증기록.md`
- 개인정보가 없는 집계 통계입니다.

## 실행 (11주차 가상환경)
```bash
python -m pip install -r requirements.txt   # 처음 한 번
python -m streamlit run app.py
python -m pytest tests -q                   # 데이터 검산 (pytest가 있을 때)
```
데이터를 다시 만들려면 `python scripts/build_data.py`

## 배포 (12주차)
GitHub 공개 저장소에 아래 파일을 올리고 share.streamlit.io에서 Create app → Main file path `app.py`
```
app.py, requirements.txt, README.md, .gitignore,
.streamlit/config.toml, data/digital_divide_2025.csv,
scripts/build_data.py, tests/test_data.py, docs/*.md
```
API 키·비밀번호·개인정보는 없습니다. 차트는 모두 Plotly라 서버에 한글 글꼴이 없어도 글자가 깨지지 않습니다.

## 대시보드 구성
1. 접근 vs 역량 추이 — 접근할 수 있는가, 쓸 수 있는가?
2. 계층별 추이 — 누가 어떻게 달라졌나?
3. 과업별 이용 능력 — 어떤 일이 특히 어려운가?
4. 고령층 안의 차이 — 나이만의 문제인가?
5. AI 비이용 이유 — 새 기술에서도 반복되는가?
6. 해석 — 데이터 / 선행연구 / 가설을 나눠 적기
