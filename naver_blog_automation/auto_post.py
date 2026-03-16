"""
AI 기반 네이버 블로그 자동 포스팅 메인 실행 스크립트

워크플로우:
  1. 사용자 프롬프트 입력
  2. Claude (claude-opus-4-6)로 제목 + 본문 생성
  3. Gemini Imagen으로 블로그 이미지 생성
  4. 네이버 블로그에 자동 게시

사용 예시:
  # 대화형 모드
  python auto_post.py

  # CLI 모드
  python auto_post.py --prompt "파이썬으로 업무 자동화하는 5가지 방법" --publish

  # 이미지 생략
  python auto_post.py --prompt "주제" --no-image --publish
"""

import argparse
import os
import sys
import tempfile
import shutil
from getpass import getpass
from dotenv import load_dotenv

from content_generator import ClaudeContentGenerator, BlogContent
from image_generator import get_image_generator
from naver_blog import NaverBlogAutomation

load_dotenv()


def print_banner():
    print("=" * 60)
    print("  🤖 AI 네이버 블로그 자동화")
    print("  Claude (글 작성) + Gemini (이미지) + Naver Blog")
    print("=" * 60)


def interactive_mode() -> dict:
    """대화형 입력"""
    print_banner()

    config = {}

    # 네이버 계정
    print("\n[ 네이버 계정 ]")
    config["username"] = os.getenv("NAVER_USERNAME") or input("네이버 아이디: ").strip()
    config["password"] = os.getenv("NAVER_PASSWORD") or getpass("네이버 비밀번호: ")

    # 블로그 주제
    print("\n[ 블로그 내용 ]")
    config["prompt"] = input("블로그 주제/프롬프트: ").strip()

    # 글 옵션
    print("\n글쓰기 톤:")
    print("  1. 친근한 (기본)")
    print("  2. 전문적인")
    print("  3. 유머러스한")
    print("  4. 정보성")
    tone_map = {"1": "친근한", "2": "전문적인", "3": "유머러스한", "4": "정보성"}
    tone_input = input("선택 (1~4, 기본값 1): ").strip()
    config["tone"] = tone_map.get(tone_input, "친근한")

    print("\n글 길이:")
    print("  1. 짧게 (~500자)")
    print("  2. 중간 (~1000자, 기본)")
    print("  3. 길게 (~2000자)")
    length_map = {"1": "짧게", "2": "중간", "3": "길게"}
    length_input = input("선택 (1~3, 기본값 2): ").strip()
    config["length"] = length_map.get(length_input, "중간")

    # 이미지 생성 여부
    print("\n[ 이미지 설정 ]")
    use_image = input("Gemini로 이미지 자동 생성? (Y/n): ").strip().lower()
    config["use_image"] = use_image != "n"
    config["image_count"] = 1

    if config["use_image"]:
        count_input = input("생성할 이미지 수 (1~3, 기본값 1): ").strip()
        config["image_count"] = int(count_input) if count_input.isdigit() else 1

    # 게시 설정
    print("\n[ 게시 설정 ]")
    publish_input = input("바로 게시? (y/N, 기본값: 임시저장): ").strip().lower()
    config["publish"] = publish_input == "y"

    headless_input = input("브라우저 숨김 모드? (y/N): ").strip().lower()
    config["headless"] = headless_input == "y"

    return config


def generate_content(config: dict) -> BlogContent:
    """Claude로 콘텐츠 생성"""
    print("\n" + "─" * 60)
    print("  📝 Claude가 블로그 글을 작성합니다...")
    print("─" * 60)

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("[-] ANTHROPIC_API_KEY가 설정되지 않았습니다.")
        sys.exit(1)

    generator = ClaudeContentGenerator(api_key=api_key)
    content = generator.generate(
        user_prompt=config["prompt"],
        tone=config.get("tone", "친근한"),
        length=config.get("length", "중간"),
    )

    print(f"\n✅ 제목: {content.title}")
    print(f"✅ 태그: {', '.join(content.tags)}")
    print(f"✅ 이미지 프롬프트: {content.image_prompt[:80]}...")
    print(f"✅ 본문 길이: {len(content.content)}자")

    return content


def generate_images(content: BlogContent, config: dict, save_dir: str) -> list[str]:
    """Gemini로 이미지 생성"""
    if not config.get("use_image", True):
        return []

    print("\n" + "─" * 60)
    print("  🎨 Gemini Imagen이 이미지를 생성합니다...")
    print("─" * 60)

    gemini_key = os.getenv("GEMINI_API_KEY")
    gen = get_image_generator(api_key=gemini_key)

    image_count = config.get("image_count", 1)

    try:
        paths = gen.generate(
            prompt=content.image_prompt,
            save_path=os.path.join(save_dir, "blog_image.jpg"),
            count=image_count,
            aspect_ratio="16:9",
        )
        print(f"✅ 이미지 {len(paths)}개 생성 완료")
        return paths
    except Exception as e:
        print(f"[-] 이미지 생성 실패: {e}")
        return []


def post_to_naver(content: BlogContent, image_paths: list[str], config: dict) -> bool:
    """네이버 블로그에 게시"""
    print("\n" + "─" * 60)
    print("  📤 네이버 블로그에 게시합니다...")
    print("─" * 60)
    print(f"  제목: {content.title}")
    print(f"  이미지: {len(image_paths)}개")
    print(f"  태그: {', '.join(content.tags[:5])}")
    print(f"  게시 여부: {'즉시 게시' if config.get('publish') else '임시저장'}")
    print("─" * 60)

    with NaverBlogAutomation(headless=config.get("headless", False)) as bot:
        # 로그인
        if not bot.login(config["username"], config["password"]):
            print("[-] 로그인 실패")
            return False

        # 글 작성 + 이미지 삽입
        success = bot.write_post(
            title=content.title,
            content=content.content,
            tags=content.tags,
            category=config.get("category"),
            publish=config.get("publish", False),
            image_paths=image_paths,
        )

    return success


def run(config: dict):
    """전체 워크플로우 실행"""
    tmp_dir = tempfile.mkdtemp(prefix="naver_blog_auto_")

    try:
        # 1. Claude로 콘텐츠 생성
        content = generate_content(config)

        # 2. Gemini로 이미지 생성
        image_paths = generate_images(content, config, save_dir=tmp_dir)

        # 3. 네이버 블로그에 게시
        success = post_to_naver(content, image_paths, config)

        if success:
            print("\n" + "=" * 60)
            print("  ✅ 블로그 게시 완료!")
            print(f"  제목: {content.title}")
            print("=" * 60)
        else:
            print("\n[-] 게시 실패")
            sys.exit(1)

    finally:
        # 임시 파일 정리
        if os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(
        description="AI 기반 네이버 블로그 자동 포스팅 (Claude + Gemini)",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("--prompt", help="블로그 주제/프롬프트")
    parser.add_argument("--username", help="네이버 아이디")
    parser.add_argument("--password", help="네이버 비밀번호")
    parser.add_argument(
        "--tone",
        choices=["친근한", "전문적인", "유머러스한", "정보성"],
        default="친근한",
        help="글쓰기 톤 (기본값: 친근한)"
    )
    parser.add_argument(
        "--length",
        choices=["짧게", "중간", "길게"],
        default="중간",
        help="글 길이 (기본값: 중간)"
    )
    parser.add_argument("--category", help="카테고리")
    parser.add_argument("--image-count", type=int, default=1, help="생성할 이미지 수 (기본값: 1)")
    parser.add_argument("--no-image", action="store_true", help="이미지 생성 건너뜀")
    parser.add_argument("--publish", action="store_true", help="즉시 게시 (없으면 임시저장)")
    parser.add_argument("--headless", action="store_true", help="브라우저 숨김 모드")

    args = parser.parse_args()

    # CLI 모드: 프롬프트가 있으면 CLI, 없으면 대화형
    if args.prompt:
        config = {
            "username": args.username or os.getenv("NAVER_USERNAME") or input("네이버 아이디: "),
            "password": args.password or os.getenv("NAVER_PASSWORD") or getpass("네이버 비밀번호: "),
            "prompt": args.prompt,
            "tone": args.tone,
            "length": args.length,
            "category": args.category,
            "use_image": not args.no_image,
            "image_count": args.image_count,
            "publish": args.publish,
            "headless": args.headless,
        }
    else:
        config = interactive_mode()

    run(config)


if __name__ == "__main__":
    main()
