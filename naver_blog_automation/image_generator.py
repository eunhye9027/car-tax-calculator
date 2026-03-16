"""
Gemini Imagen API를 사용한 블로그 이미지 자동 생성 모듈

블로그 내용에 맞는 이미지를 제미나이 Imagen으로 생성하고 로컬에 저장합니다.
"""

import os
import tempfile
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class GeminiImageGenerator:
    """Gemini Imagen API를 사용한 이미지 생성기"""

    DEFAULT_MODEL = "imagen-3.0-generate-002"

    def __init__(self, api_key: str = None):
        """
        초기화

        Args:
            api_key: Google API 키 (없으면 환경변수 GEMINI_API_KEY 사용)
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY가 설정되지 않았습니다. "
                ".env 파일 또는 환경변수에 GEMINI_API_KEY를 설정하세요."
            )
        self._client = None

    def _get_client(self):
        """Gemini 클라이언트 lazy 초기화"""
        if self._client is None:
            from google import genai
            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def generate(
        self,
        prompt: str,
        save_path: str = None,
        count: int = 1,
        aspect_ratio: str = "16:9",
    ) -> list[str]:
        """
        이미지 생성 및 저장

        Args:
            prompt: 이미지 생성 프롬프트 (영어 권장)
            save_path: 저장 경로 (None이면 임시 디렉토리에 저장)
            count: 생성할 이미지 수 (1~4)
            aspect_ratio: 이미지 비율 ("1:1", "4:3", "16:9", "9:16")

        Returns:
            저장된 이미지 파일 경로 목록
        """
        from google.genai import types

        # 블로그 헤더 이미지에 최적화된 프롬프트 보강
        enhanced_prompt = self._enhance_prompt(prompt)

        print(f"[*] Gemini Imagen으로 이미지 생성 중...")
        print(f"[*] 프롬프트: {enhanced_prompt[:100]}...")

        client = self._get_client()

        try:
            response = client.models.generate_images(
                model=self.DEFAULT_MODEL,
                prompt=enhanced_prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=count,
                    output_mime_type="image/jpeg",
                    aspect_ratio=aspect_ratio,
                ),
            )
        except Exception as e:
            print(f"[-] 이미지 생성 실패: {e}")
            raise

        saved_paths = []
        for i, generated_image in enumerate(response.generated_images):
            if save_path:
                if count > 1:
                    base, ext = os.path.splitext(save_path)
                    file_path = f"{base}_{i+1}{ext}"
                else:
                    file_path = save_path
            else:
                # 임시 디렉토리에 저장
                tmp_dir = tempfile.mkdtemp(prefix="naver_blog_img_")
                file_path = os.path.join(tmp_dir, f"blog_image_{i+1}.jpg")

            # 이미지 데이터 저장
            image_bytes = generated_image.image.image_bytes
            with open(file_path, "wb") as f:
                f.write(image_bytes)

            saved_paths.append(file_path)
            print(f"[+] 이미지 저장 완료: {file_path}")

        return saved_paths

    def generate_for_blog(self, title: str, content_summary: str, save_dir: str = None) -> list[str]:
        """
        블로그용 이미지 생성 (헤더 + 본문 이미지)

        Args:
            title: 블로그 제목
            content_summary: 블로그 내용 요약
            save_dir: 저장 디렉토리 (None이면 임시 디렉토리)

        Returns:
            저장된 이미지 파일 경로 목록
        """
        if save_dir:
            Path(save_dir).mkdir(parents=True, exist_ok=True)

        # 헤더 이미지 (16:9 비율)
        header_prompt = f"""Professional blog header image for article titled '{title}'.
Topic: {content_summary[:200]}.
Style: modern, clean, professional photography or illustration.
High quality, vibrant colors, no text overlay."""

        header_path = os.path.join(save_dir, "header.jpg") if save_dir else None
        header_images = self.generate(
            prompt=header_prompt,
            save_path=header_path,
            count=1,
            aspect_ratio="16:9"
        )

        return header_images

    def _enhance_prompt(self, prompt: str) -> str:
        """이미지 품질을 높이기 위한 프롬프트 보강"""
        quality_suffix = (
            ", high quality, professional photography, "
            "sharp focus, well-lit, detailed, 8k resolution"
        )

        # 이미 품질 관련 키워드가 있으면 그대로 사용
        quality_keywords = ["high quality", "professional", "detailed", "8k", "4k"]
        has_quality = any(kw in prompt.lower() for kw in quality_keywords)

        if not has_quality:
            return prompt + quality_suffix
        return prompt


class MockImageGenerator:
    """
    API 키 없이 테스트할 수 있는 Mock 이미지 생성기

    실제 이미지 대신 플레이스홀더 이미지를 다운로드합니다.
    """

    def __init__(self):
        pass

    def generate(self, prompt: str, save_path: str = None, count: int = 1, aspect_ratio: str = "16:9") -> list[str]:
        """플레이스홀더 이미지 생성 (테스트용)"""
        import urllib.request

        # 비율에 따른 크기 설정
        sizes = {
            "16:9": "1280x720",
            "4:3": "1024x768",
            "1:1": "800x800",
            "9:16": "720x1280",
        }
        size = sizes.get(aspect_ratio, "1280x720")
        w, h = size.split("x")

        saved_paths = []
        for i in range(count):
            if save_path:
                file_path = save_path if count == 1 else f"{save_path[:-4]}_{i+1}.jpg"
            else:
                tmp_dir = tempfile.mkdtemp(prefix="naver_blog_img_")
                file_path = os.path.join(tmp_dir, f"blog_image_{i+1}.jpg")

            # picsum.photos에서 랜덤 이미지 다운로드
            url = f"https://picsum.photos/{w}/{h}"
            try:
                urllib.request.urlretrieve(url, file_path)
                print(f"[+] 플레이스홀더 이미지 저장: {file_path}")
            except Exception as e:
                print(f"[-] 이미지 다운로드 실패: {e}")
                continue

            saved_paths.append(file_path)

        return saved_paths

    def generate_for_blog(self, title: str, content_summary: str, save_dir: str = None) -> list[str]:
        """블로그용 Mock 이미지 생성"""
        if save_dir:
            Path(save_dir).mkdir(parents=True, exist_ok=True)

        header_path = os.path.join(save_dir, "header.jpg") if save_dir else None
        return self.generate(save_path=header_path, count=1, aspect_ratio="16:9")


def get_image_generator(api_key: str = None, mock: bool = False):
    """
    상황에 맞는 이미지 생성기 반환

    Args:
        api_key: Gemini API 키
        mock: True이면 Mock 생성기 반환 (테스트용)

    Returns:
        GeminiImageGenerator 또는 MockImageGenerator
    """
    if mock:
        print("[!] Mock 이미지 생성기 사용 (플레이스홀더 이미지)")
        return MockImageGenerator()

    key = api_key or os.getenv("GEMINI_API_KEY")
    if not key:
        print("[!] GEMINI_API_KEY 없음 → Mock 이미지 생성기로 대체")
        return MockImageGenerator()

    return GeminiImageGenerator(api_key=key)


if __name__ == "__main__":
    # 테스트
    gen = get_image_generator()
    paths = gen.generate(
        prompt="A beautiful Korean blog about technology and automation, modern design",
        count=1,
        aspect_ratio="16:9"
    )
    print(f"생성된 이미지: {paths}")
