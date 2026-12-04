# 갈아타기 내비게이터

1주택자가 상급지로 옮길 때 필요한 금융 의사결정 모델입니다. 부동산금융모델링 기말과제로 만들었습니다.

- **모듈 ①** 두 지역 가격 차이 분석: 한국부동산원 R-ONE 월간 아파트 매매가격지수
- **모듈 ②** 자금조달 계산: LTV·가격별 한도·스트레스 DSR, 취득세, 중개보수
- **모듈 ③④** 먼저 팔기 vs 먼저 사기 시나리오와 몬테카를로 리스크(5,000회)
- **보너스** 12개월 기다리면 갈아타기 차액이 얼마나 변하는지
- **금리 환경**: 한국은행 ECOS 기준금리, 주담대 금리

## 파일 구성

```
index.html                      웹페이지 (data/data.json을 읽어 계산)
data/data.json                  데이터 (처음에는 가상 샘플)
scripts/fetch_data.py           R-ONE·ECOS API 수집 스크립트
scripts/make_sample.py          가상 샘플 생성기 (키 발급 전 화면 확인용)
.github/workflows/update-data.yml  매월 자동 수집 (수동 실행 가능)
```

## 설치 순서

### 1. API 키 발급 (둘 다 무료)

| API | 발급 위치 |
|---|---|
| R-ONE | https://www.reb.or.kr/r-one → 로그인 → Open API → 인증키 발급 |
| ECOS | https://ecos.bok.or.kr/api → 로그인 → 인증키 신청 |

### 2. GitHub 저장소 만들기

1. GitHub에서 새 저장소를 만듭니다. 예: `move-up-navigator` (Public)
2. 이 폴더의 파일을 모두 올립니다.
   `.github` 폴더는 드래그로 안 올라갈 수 있습니다. 그럴 때는 **Add file → Create new file**을 누르고 파일 이름 칸에 `.github/workflows/update-data.yml`을 입력한 뒤 내용을 붙여넣으세요.

### 3. API 키 등록 (Secrets)

저장소 **Settings → Secrets and variables → Actions → New repository secret**에서 두 개를 등록합니다.

- `RONE_API_KEY` = R-ONE 인증키
- `ECOS_API_KEY` = ECOS 인증키

### 4. GitHub Pages 켜기

**Settings → Pages → Source: Deploy from a branch → Branch: main / (root) → Save**

1~2분 뒤 아래 주소로 접속됩니다.
`https://<계정>.github.io/move-up-navigator/`

### 5. 실제 데이터 받기

**Actions 탭 → "데이터 갱신 (R-ONE · ECOS)" → Run workflow**

성공하면 `data/data.json`이 실제 데이터로 바뀌고, 페이지 상단의 노란 "가상 샘플" 안내가 사라집니다.
이후 매월 2일과 17일에 자동으로 갱신됩니다.

- push 권한 오류가 나면 **Settings → Actions → General → Workflow permissions**를 **Read and write**로 바꾸세요.
- 실패하면 Actions 로그의 `[fetch]` 줄을 확인하세요.

## 모델 가정 (요약)

- 대출 한도 = min(LTV 한도, 주택가격별 한도, DSR 한도)
  - LTV는 규제지역 40%, 비규제지역 70%
  - 주택가격별 한도는 15억 이하 6억, 15~25억 4억, 25억 초과 2억
  - DSR은 40%이며 스트레스 가산금리를 적용해 계산
- 취득세는 1주택(일시적 2주택) 세율에 지방교육세를 더하고, 85㎡를 넘으면 농특세도 더합니다.
- 중개보수는 법정 상한요율(부가세 별도), 양도세는 비과세로 가정합니다.
- 두 지역의 월간 로그수익률은 이변량 정규분포로 시뮬레이션합니다(과거 평균·표준편차·상관계수 사용).
- B안의 매도 소요기간은 기하분포를 따르고, 처분 기한을 넘기면 기한 시점에 급매한다고 가정합니다.

학습용 모델이며 투자·세무 자문이 아닙니다.
