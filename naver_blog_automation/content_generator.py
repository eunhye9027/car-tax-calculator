"""
Claude API를 사용한 블로그 콘텐츠 자동 생성 모듈

사용자가 입력한 프롬프트를 기반으로 네이버 블로그 제목과 본문을 생성합니다.
"""

import os
import json
import anthropic
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class BlogContent:
    """생성된 블로그 콘텐츠"""
    title: str
    content: str
    tags: list[str]
    image_prompt: str  # 제미나이 이미지 생성에 사용할 프롬프트


class ClaudeContentGenerator:
    """Claude API를 사용한 블로그 콘텐츠 생성기"""

    SYSTEM_PROMPT = """당신은 네이버 블로그 전문 작가입니다.
사용자의 주제/프롬프트를 받아 SEO에 최적화된 블로그 글을 작성합니다.

다음 규칙을 따르세요:
1. 제목은 클릭하고 싶은 흥미로운 제목으로 작성 (50자 이내)
2. 본문은 자연스럽고 읽기 쉬운 한국어로 작성
3. 소제목(##)을 사용해 구조적으로 구성
4. 독자에게 실질적인 도움이 되는 정보 포함
5. 적절한 이모지를 사용하여 가독성 향상
6. 마지막에 핵심 내용을 요약하는 마무리 문단 포함
7. 태그는 관련성 높은 키워드 5~10개로 구성

반드시 아래 JSON 형식으로만 응답하세요:
{
  "title": "블로그 제목",
  "content": "블로그 본문 (마크다운 형식)",
  "tags": ["태그1", "태그2", "태그3"],
  "image_prompt": "이미지 생성을 위한 영어 프롬프트 (상세하고 구체적으로)"
}"""

    def __init__(self, api_key: str = None):
        """
        초기화

        Args:
            api_key: Anthropic API 키 (없으면 환경변수 ANTHROPIC_API_KEY 사용)
        """
        self.client = anthropic.Anthropic(
            api_key=api_key or os.getenv("ANTHROPIC_API_KEY")
        )

    def generate(self, user_prompt: str, tone: str = "친근한", length: str = "중간") -> BlogContent:
        """
        블로그 콘텐츠 생성

        Args:
            user_prompt: 사용자가 입력한 블로그 주제/프롬프트
            tone: 글쓰기 톤 ("친근한", "전문적인", "유머러스한", "정보성")
            length: 글 길이 ("짧게" = ~500자, "중간" = ~1000자, "길게" = ~2000자)

        Returns:
            BlogContent 객체
        """
        length_guide = {
            "짧게": "500자 내외",
            "중간": "1000~1500자",
            "길게": "2000자 이상"
        }

        prompt = f"""다음 주제로 네이버 블로그 글을 작성해 주세요.

주제/요청: {user_prompt}
글쓰기 톤: {tone}
글 길이: {length_guide.get(length, '1000~1500자')}

JSON 형식으로만 응답해 주세요."""

        print(f"[*] Claude로 콘텐츠 생성 중... (모델: claude-opus-4-6)")

        # 스트리밍으로 긴 콘텐츠 생성
        full_response = ""
        with self.client.messages.stream(
            model="claude-opus-4-6",
            max_tokens=4096,
            thinking={"type": "adaptive"},
            system=self.SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            for text in stream.text_stream:
                full_response += text
                print(text, end="", flush=True)

        print("\n")

        # JSON 파싱
        return self._parse_response(full_response)

    def generate_title_only(self, topic: str, count: int = 5) -> list[str]:
        """
        제목만 여러 개 생성 (A/B 테스트용)

        Args:
            topic: 블로그 주제
            count: 생성할 제목 수

        Returns:
            제목 목록
        """
        response = self.client.messages.create(
            model="claude-opus-4-6",
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": f"""다음 주제로 매력적인 블로그 제목을 {count}개 생성해 주세요.
주제: {topic}

JSON 배열 형식으로만 응답하세요:
["제목1", "제목2", "제목3", ...]"""
            }]
        )

        text = response.content[0].text
        return self._parse_json_array(text)

    def _parse_response(self, response_text: str) -> BlogContent:
        """응답 텍스트를 BlogContent로 파싱"""
        # JSON 블록 추출
        text = response_text.strip()

        # ```json ... ``` 형식 처리
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            text = text[start:end].strip()

        # JSON 객체 시작/끝 찾기
        if "{" in text:
            start = text.find("{")
            end = text.rfind("}") + 1
            text = text[start:end]

        try:
            data = json.loads(text)
            return BlogContent(
                title=data.get("title", ""),
                content=data.get("content", ""),
                tags=data.get("tags", []),
                image_prompt=data.get("image_prompt", ""),
            )
        except json.JSONDecodeError as e:
            print(f"[!] JSON 파싱 실패: {e}")
            print(f"[!] 원본 응답:\n{response_text[:500]}...")
            # 파싱 실패 시 기본값 반환
            return BlogContent(
                title="블로그 글",
                content=response_text,
                tags=[],
                image_prompt="beautiful blog header image, professional photography",
            )

    def _parse_json_array(self, text: str) -> list[str]:
        """JSON 배열 파싱"""
        text = text.strip()
        if "```" in text:
            start = text.find("```") + 3
            if text[start:start+4] == "json":
                start += 4
            end = text.find("```", start)
            text = text[start:end].strip()

        if "[" in text:
            start = text.find("[")
            end = text.rfind("]") + 1
            text = text[start:end]

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return []


if __name__ == "__main__":
    # 테스트
    generator = ClaudeContentGenerator()
    content = generator.generate(
        user_prompt="2024년 최신 파이썬 자동화 도구 추천",
        tone="친근한",
        length="중간"
    )
    print(f"\n제목: {content.title}")
    print(f"태그: {content.tags}")
    print(f"이미지 프롬프트: {content.image_prompt}")
    print(f"\n본문 미리보기:\n{content.content[:200]}...")
