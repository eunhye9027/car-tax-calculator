# 네이버 블로그 글쓰기 자동화

Selenium을 이용해 네이버 블로그에 자동으로 글을 게시하는 Python 프로그램입니다.

## 요구사항

- Python 3.8 이상
- Google Chrome 브라우저
- ChromeDriver (Chrome 버전과 일치해야 함)

## 설치

```bash
pip install -r requirements.txt
```

## ChromeDriver 설치

`webdriver-manager`가 자동으로 ChromeDriver를 관리합니다. 만약 수동으로 설치하려면:

1. [ChromeDriver 다운로드](https://chromedriver.chromium.org/downloads)에서 Chrome 버전에 맞는 드라이버 다운로드
2. PATH에 추가하거나 `--driver-path` 옵션으로 경로 지정

## 환경변수 설정 (선택사항)

`.env.example`을 복사해 `.env` 파일을 만들고 계정 정보를 저장하면 매번 입력하지 않아도 됩니다:

```bash
cp .env.example .env
# .env 파일을 열어 아이디/비밀번호 입력
```

## 사용법

### 1. 단일 글 작성 (대화형)

```bash
python main.py
```

실행 후 대화형으로 제목, 내용, 태그 등을 입력합니다.

### 2. 단일 글 작성 (CLI 인자)

```bash
python main.py \
  --username 네이버아이디 \
  --password 비밀번호 \
  --title "글 제목" \
  --content "글 내용" \
  --tags "태그1,태그2" \
  --publish
```

### 3. 파일에서 내용 불러오기

```bash
python main.py \
  --username 아이디 \
  --password 비밀번호 \
  --title "글 제목" \
  --content-file content.txt \
  --tags "파이썬,자동화" \
  --publish
```

### 4. 일괄 게시 (CSV)

```bash
# 샘플 파일 생성
python batch_post.py --create-sample

# CSV로 일괄 게시
python batch_post.py --input posts.csv --username 아이디 --delay 10
```

CSV 파일 형식:
```csv
title,content,tags,category,publish
"글 제목 1","내용 1","태그1,태그2","카테고리",true
"글 제목 2","내용 2","","",false
```

### 5. 일괄 게시 (JSON)

```bash
python batch_post.py --input posts.json
```

JSON 파일 형식:
```json
[
  {
    "title": "글 제목",
    "content": "글 내용",
    "tags": ["태그1", "태그2"],
    "category": "카테고리",
    "publish": true
  }
]
```

## 주요 옵션

| 옵션 | 설명 |
|------|------|
| `--headless` | 브라우저를 화면에 표시하지 않고 백그라운드 실행 |
| `--publish` | 즉시 게시 (없으면 임시저장) |
| `--delay N` | 일괄 게시 시 포스트 간 대기 시간(초) |

## 주의사항

- 네이버 2단계 인증이 설정된 경우, 첫 로그인 시 수동으로 인증을 완료해야 합니다.
- 자동화 봇 감지를 피하기 위해 각 동작 사이에 적절한 딜레이가 설정되어 있습니다.
- 지나치게 빠른 속도로 글을 게시하면 네이버에서 계정이 제한될 수 있습니다.
- 개인 용도로만 사용하고 네이버 이용약관을 준수하세요.
