# Beyond Access — 기술은 왜 인간에게 적응을 요구하는가?

**접근 이후에 남는 격차: 공공데이터로 본 디지털·AI 이용 장벽**

2026-2 산업데이터시각화 개인 프로젝트 · 송진우

- 배포 URL: https://beyond-access.streamlit.app/
- 연구 질문: 디지털 기술의 이용 역량 격차는 어떤 사용자 집단과 과업에서 나타나며, 이러한 결과는 인간 중심 기술 설계에 어떤 시사점을 제공하는가?
- 핵심 사용자: UX/UI 디자이너 · UX 연구자 · IT·AI 서비스 기획자 (보조: 디지털 포용 정책 담당자 · 디지털 교육기관)

## 구성 (HCI 연구 절차)
| STEP | 질문 | 차트 |
|---|---|---|
| 01 문제 발견 | 접근할 수 있으면 쓸 수 있는가? | 접근·활용·역량 추이 (선) |
| 02 사용자 분석 | 누구에게 격차가 나타나는가? | 계층별 비교 (묶은 막대) |
| 03 과업 분석 ★ | 어떤 과업에서 격차가 나타나는가? | PC·모바일 7개 과업 (가로 막대) |
| 04 사용자 다양성 | 고령층은 하나의 집단인가? | 고령층 내부 연령·소득·성별 (묶은 막대) |
| 05 인간–AI 상호작용 ★ | AI 시대에도 격차는 존재하는가? | AI 경험률 (막대, 기존 역량 병기), 비이용 이유 (가로 막대) |
| 06 설계 시사점 | 기술이 인간에게 적응하려면? | 설계 의사결정 지원, 활용 시나리오 |
| 07 후속 검증 | 무엇을 검증해야 하는가? | 사용성 평가 지표 |

각 STEP은 **Observed Evidence**(데이터에서 관찰된 사실) / **HCI Interpretation**(이론에 근거한 해석) / **Design Hypothesis**(검증이 필요한 가설)로 구분합니다.

## 데이터
- 과학기술정보통신부·NIA, 「2025 디지털정보격차 실태조사 보고서」(2026.3, 국가승인통계 제120017호)
  https://www.nia.or.kr/site/nia_kor/ex/bbs/View.do?bcIdx=29168&cbIdx=81623&parentSeq=29168
- 보고서에 공표된 집계값만 사용(개인정보 없음). 384행 전체를 원문 PDF와 대조 → `docs/01_데이터_출처_검증기록.md`

## 실행
```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
# 개발·검증(선택): python -m pip install -r requirements-dev.txt && python -m pytest tests -q   → 72 passed
```

## 문서
- `docs/01` 데이터 출처·검증 기록 · `docs/02` 작업 기록 · `docs/03` 코드 작동 원리
- `docs/04` 분석 해설, 4분 발표 대본, 예상 질문 · `docs/05` 테스트 결과서 · `docs/06` 배포 체크리스트
- `docs/screenshots` 개선 전후 화면(`before`/`after`, 디자인 `design_before`/`design_after`)

## AI 사용 내역
ChatGPT(초기 주제 탐색·수치 조사), Claude(수치 판독·대조, 코드 작성, 디자인 개선, 문헌 서지 확인, 브라우저 테스트). 모든 수치는 원문 쪽수로 확인할 수 있습니다.
