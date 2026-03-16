"""
네이버 블로그 글쓰기 자동화 - CLI 실행 스크립트

사용 예시:
    # 기본 사용 (대화형)
    python main.py

    # 인자로 직접 입력
    python main.py --username 아이디 --password 비밀번호 \
        --title "글 제목" --content "글 내용" \
        --tags "태그1,태그2" --publish
"""

import argparse
import os
import sys
from getpass import getpass
from dotenv import load_dotenv
from naver_blog import NaverBlogAutomation

load_dotenv()


def get_multiline_input(prompt: str) -> str:
    """여러 줄 입력 받기 (빈 줄 2번 입력 시 종료)"""
    print(prompt)
    print("(입력 완료 시 빈 줄에서 Enter 두 번 누르세요)")
    lines = []
    empty_count = 0
    while True:
        line = input()
        if line == "":
            empty_count += 1
            if empty_count >= 2:
                break
            lines.append("")
        else:
            empty_count = 0
            lines.append(line)
    return "\n".join(lines).strip()


def load_content_from_file(filepath: str) -> str:
    """파일에서 내용 불러오기"""
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def interactive_mode() -> dict:
    """대화형 모드로 입력 받기"""
    print("=" * 50)
    print("  네이버 블로그 글쓰기 자동화")
    print("=" * 50)

    config = {}

    # 계정 정보
    config["username"] = os.getenv("NAVER_USERNAME") or input("네이버 아이디: ").strip()
    config["password"] = os.getenv("NAVER_PASSWORD") or getpass("네이버 비밀번호: ")

    # 글 제목
    config["title"] = input("\n글 제목: ").strip()

    # 내용 입력 방식 선택
    print("\n본문 입력 방식:")
    print("  1. 직접 입력")
    print("  2. 파일에서 불러오기")
    choice = input("선택 (1/2): ").strip()

    if choice == "2":
        filepath = input("파일 경로: ").strip()
        config["content"] = load_content_from_file(filepath)
        print(f"[+] 파일 로드 완료 ({len(config['content'])}자)")
    else:
        config["content"] = get_multiline_input("\n본문 내용:")

    # 태그
    tags_input = input("\n태그 (쉼표로 구분, 없으면 Enter): ").strip()
    config["tags"] = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []

    # 카테고리
    config["category"] = input("카테고리 (없으면 Enter): ").strip() or None

    # 게시 여부
    publish_input = input("\n바로 게시하시겠습니까? (y/N): ").strip().lower()
    config["publish"] = publish_input == "y"

    # 헤드리스 모드
    headless_input = input("브라우저를 숨기고 실행? (y/N): ").strip().lower()
    config["headless"] = headless_input == "y"

    return config


def run(config: dict):
    """자동화 실행"""
    print("\n" + "=" * 50)
    print(f"  제목: {config['title']}")
    print(f"  태그: {config.get('tags', [])}")
    print(f"  카테고리: {config.get('category', '없음')}")
    print(f"  게시 여부: {'게시' if config.get('publish') else '임시저장'}")
    print("=" * 50 + "\n")

    with NaverBlogAutomation(headless=config.get("headless", False)) as bot:
        # 로그인
        if not bot.login(config["username"], config["password"]):
            print("[-] 로그인에 실패했습니다. 프로그램을 종료합니다.")
            sys.exit(1)

        # 글 작성
        success = bot.write_post(
            title=config["title"],
            content=config["content"],
            tags=config.get("tags"),
            category=config.get("category"),
            publish=config.get("publish", False),
        )

        if success:
            print("\n[+] 작업이 완료되었습니다!")
        else:
            print("\n[-] 작업 중 문제가 발생했습니다.")
            sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="네이버 블로그 글쓰기 자동화",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("--username", help="네이버 아이디")
    parser.add_argument("--password", help="네이버 비밀번호")
    parser.add_argument("--title", help="글 제목")
    parser.add_argument("--content", help="글 내용 (텍스트)")
    parser.add_argument("--content-file", help="글 내용 파일 경로")
    parser.add_argument("--tags", help="태그 (쉼표로 구분, 예: 태그1,태그2)")
    parser.add_argument("--category", help="카테고리 이름")
    parser.add_argument("--publish", action="store_true", help="게시 (없으면 임시저장)")
    parser.add_argument("--headless", action="store_true", help="브라우저 숨김 모드")

    args = parser.parse_args()

    # 모든 필수 인자가 있으면 CLI 모드, 아니면 대화형 모드
    if args.username and args.password and args.title and (args.content or args.content_file):
        content = args.content
        if args.content_file:
            content = load_content_from_file(args.content_file)

        config = {
            "username": args.username,
            "password": args.password,
            "title": args.title,
            "content": content,
            "tags": [t.strip() for t in args.tags.split(",")] if args.tags else [],
            "category": args.category,
            "publish": args.publish,
            "headless": args.headless,
        }
    else:
        config = interactive_mode()

    run(config)


if __name__ == "__main__":
    main()
