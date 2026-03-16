"""
네이버 블로그 일괄 포스팅 자동화

CSV 또는 JSON 파일로부터 여러 글을 순차적으로 자동 게시합니다.

CSV 형식 (posts.csv):
    title,content,tags,category,publish
    "글 제목 1","내용 1","태그1,태그2","카테고리1",true
    "글 제목 2","내용 2","태그3","카테고리2",false

JSON 형식 (posts.json):
    [
      {
        "title": "글 제목 1",
        "content": "내용 1",
        "tags": ["태그1", "태그2"],
        "category": "카테고리1",
        "publish": true
      }
    ]
"""

import csv
import json
import os
import sys
import time
import argparse
from getpass import getpass
from dotenv import load_dotenv
from naver_blog import NaverBlogAutomation

load_dotenv()


def load_posts_from_csv(filepath: str) -> list:
    """CSV 파일에서 포스트 목록 로드"""
    posts = []
    with open(filepath, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            post = {
                "title": row.get("title", "").strip(),
                "content": row.get("content", "").strip(),
                "tags": [t.strip() for t in row.get("tags", "").split(",") if t.strip()],
                "category": row.get("category", "").strip() or None,
                "publish": row.get("publish", "false").strip().lower() == "true",
            }
            # content_file이 있으면 파일에서 내용 로드
            content_file = row.get("content_file", "").strip()
            if content_file and os.path.exists(content_file):
                with open(content_file, "r", encoding="utf-8") as cf:
                    post["content"] = cf.read()
            posts.append(post)
    return posts


def load_posts_from_json(filepath: str) -> list:
    """JSON 파일에서 포스트 목록 로드"""
    with open(filepath, "r", encoding="utf-8") as f:
        posts = json.load(f)

    # 정규화
    result = []
    for post in posts:
        if isinstance(post.get("tags"), str):
            post["tags"] = [t.strip() for t in post["tags"].split(",") if t.strip()]
        post.setdefault("publish", False)
        post.setdefault("category", None)
        post.setdefault("tags", [])
        result.append(post)
    return result


def batch_post(username: str, password: str, posts: list, delay: int = 5, headless: bool = False):
    """
    여러 글 일괄 게시

    Args:
        username: 네이버 아이디
        password: 네이버 비밀번호
        posts: 포스트 목록
        delay: 각 포스트 사이의 대기 시간 (초)
        headless: 브라우저 숨김 여부
    """
    print(f"[*] 총 {len(posts)}개의 글을 게시합니다.")

    success_count = 0
    fail_count = 0

    with NaverBlogAutomation(headless=headless) as bot:
        if not bot.login(username, password):
            print("[-] 로그인 실패. 종료합니다.")
            sys.exit(1)

        for i, post in enumerate(posts, 1):
            print(f"\n[*] ({i}/{len(posts)}) '{post['title']}' 작성 중...")

            success = bot.write_post(
                title=post["title"],
                content=post["content"],
                tags=post.get("tags"),
                category=post.get("category"),
                publish=post.get("publish", False),
            )

            if success:
                success_count += 1
                print(f"[+] ({i}/{len(posts)}) 완료!")
            else:
                fail_count += 1
                print(f"[-] ({i}/{len(posts)}) 실패!")

            if i < len(posts):
                print(f"[*] {delay}초 대기 후 다음 글 작성...")
                time.sleep(delay)

    print(f"\n{'='*40}")
    print(f"결과: 성공 {success_count}개 / 실패 {fail_count}개")
    print(f"{'='*40}")


def create_sample_files():
    """샘플 입력 파일 생성"""
    # 샘플 CSV
    csv_content = 'title,content,tags,category,publish\n"첫 번째 글","안녕하세요! 첫 번째 자동화 글입니다.","자동화,파이썬","일상",true\n"두 번째 글","두 번째 글 내용입니다.","블로그,테스트","","false"'
    with open("sample_posts.csv", "w", encoding="utf-8-sig") as f:
        f.write(csv_content)

    # 샘플 JSON
    sample_json = [
        {
            "title": "파이썬으로 네이버 블로그 자동화하기",
            "content": "오늘은 파이썬 Selenium을 이용해 네이버 블로그 글쓰기를 자동화하는 방법을 알아보겠습니다.\n\n## 준비물\n- Python 3.8+\n- Selenium\n- ChromeDriver",
            "tags": ["파이썬", "자동화", "블로그"],
            "category": "개발",
            "publish": False
        }
    ]
    with open("sample_posts.json", "w", encoding="utf-8") as f:
        json.dump(sample_json, f, ensure_ascii=False, indent=2)

    print("[+] 샘플 파일 생성 완료: sample_posts.csv, sample_posts.json")


def main():
    parser = argparse.ArgumentParser(description="네이버 블로그 일괄 포스팅")
    parser.add_argument("--input", help="입력 파일 경로 (.csv 또는 .json)")
    parser.add_argument("--username", help="네이버 아이디")
    parser.add_argument("--password", help="네이버 비밀번호")
    parser.add_argument("--delay", type=int, default=5, help="포스트 간 대기시간(초, 기본값: 5)")
    parser.add_argument("--headless", action="store_true", help="브라우저 숨김 모드")
    parser.add_argument("--create-sample", action="store_true", help="샘플 파일 생성")

    args = parser.parse_args()

    if args.create_sample:
        create_sample_files()
        return

    # 입력 파일
    input_file = args.input
    if not input_file:
        input_file = input("입력 파일 경로 (.csv 또는 .json): ").strip()

    if not os.path.exists(input_file):
        print(f"[-] 파일을 찾을 수 없습니다: {input_file}")
        sys.exit(1)

    # 포스트 로드
    if input_file.endswith(".csv"):
        posts = load_posts_from_csv(input_file)
    elif input_file.endswith(".json"):
        posts = load_posts_from_json(input_file)
    else:
        print("[-] 지원하지 않는 파일 형식입니다. (.csv 또는 .json)")
        sys.exit(1)

    print(f"[+] {len(posts)}개의 포스트를 로드했습니다.")

    # 계정 정보
    username = args.username or os.getenv("NAVER_USERNAME") or input("네이버 아이디: ").strip()
    password = args.password or os.getenv("NAVER_PASSWORD") or getpass("네이버 비밀번호: ")

    batch_post(username, password, posts, delay=args.delay, headless=args.headless)


if __name__ == "__main__":
    main()
