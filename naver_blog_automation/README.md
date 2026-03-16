# 네이버 블로그 AI 자동화

**Claude**로 제목·본문을 생성하고, **Gemini Imagen**으로 이미지를 만들어 네이버 블로그에 자동 게시합니다.

## 아키텍처

```
사용자 프롬프트
      │
      ▼
┌─────────────────┐    ┌─────────────────┐
│  Claude API     │    │  Gemini Imagen  │
│  (claude-opus)  │    │  (이미지 생성)   │
│  제목 + 본문    │    │  블로그 이미지   │
└────────┬────────┘    └────────┬────────┘
         │                      │
         └──────────┬───────────┘
                    ▼
          ┌─────────────────┐
          │  Selenium       │
          │  네이버 블로그  │
          │  자동 게시      │
          └─────────────────┘
```

## 요구사항

- Python 3.8 이상
- Google Chrome 브라우저
- API 키: Anthropic (Claude), Google (Gemini)

## 설치

```bash
pip install -r requirements.txt
```

## API 키 설정

`.env.example`을 복사해 `.env` 파일을 만들고 키를 입력합니다:

```bash
cp .env.example .env
```

```env
NAVER_USERNAME=네이버아이디
NAVER_PASSWORD=네이버비밀번호
ANTHROPIC_API_KEY=sk-ant-...       # https://console.anthropic.com
GEMINI_API_KEY=AIza...             # https://aistudio.google.com/apikey
```

## 사용법

### 🤖 AI 자동 포스팅 (추천)

**대화형 모드:**
```bash
python auto_post.py
```

**CLI 모드:**
```bash
python auto_post.py \
  --prompt "2024년 최신 파이썬 자동화 도구 TOP 5" \
  --tone 친근한 \
  --length 중간 \
  --image-count 1 \
  --publish
```

**이미지 없이 글만:**
```bash
python auto_post.py --prompt "주제" --no-image --publish
```

### ✍️ 직접 작성 포스팅

**대화형 모드:**
```bash
python main.py
```

**CLI 모드:**
```bash
python main.py \
  --username 아이디 \
  --title "글 제목" \
  --content "글 내용" \
  --tags "태그1,태그2" \
  --publish
```

### 📦 일괄 게시

```bash
# 샘플 파일 생성
python batch_post.py --create-sample

# CSV 일괄 게시
python batch_post.py --input posts.csv --delay 10
```

## 주요 옵션 (auto_post.py)

| 옵션 | 설명 |
|------|------|
| `--prompt` | 블로그 주제 |
| `--tone` | 친근한 / 전문적인 / 유머러스한 / 정보성 |
| `--length` | 짧게 / 중간 / 길게 |
| `--image-count` | 생성 이미지 수 (기본값: 1) |
| `--no-image` | 이미지 생성 건너뜀 |
| `--publish` | 즉시 게시 (없으면 임시저장) |
| `--headless` | 브라우저 숨김 모드 |

## 주의사항

- 2단계 인증이 설정된 경우 첫 로그인 시 직접 인증을 완료해야 합니다.
- Gemini API 키가 없으면 플레이스홀더 이미지로 대체됩니다.
- 개인 용도로만 사용하고 네이버 이용약관을 준수하세요.
