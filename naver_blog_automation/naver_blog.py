"""
네이버 블로그 글쓰기 자동화 모듈
Selenium을 사용하여 네이버 블로그에 자동으로 글을 게시합니다.
"""

import time
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import pyperclip


class NaverBlogAutomation:
    """네이버 블로그 글쓰기 자동화 클래스"""

    NAVER_LOGIN_URL = "https://nid.naver.com/nidlogin.login"
    NAVER_BLOG_WRITE_URL = "https://blog.naver.com/PostWriteForm.naver"

    def __init__(self, headless: bool = False, driver_path: str = None):
        """
        초기화

        Args:
            headless: 브라우저 창을 숨길지 여부 (기본값: False)
            driver_path: ChromeDriver 경로 (None이면 자동 감지)
        """
        self.driver = None
        self.wait = None
        self.headless = headless
        self.driver_path = driver_path

    def _setup_driver(self):
        """Chrome WebDriver 설정"""
        options = Options()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                             "AppleWebKit/537.36 (KHTML, like Gecko) "
                             "Chrome/120.0.0.0 Safari/537.36")
        options.add_argument("--window-size=1280,900")

        if self.driver_path:
            service = Service(self.driver_path)
            self.driver = webdriver.Chrome(service=service, options=options)
        else:
            self.driver = webdriver.Chrome(options=options)

        self.driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        self.wait = WebDriverWait(self.driver, 20)

    def login(self, username: str, password: str) -> bool:
        """
        네이버 로그인

        Args:
            username: 네이버 아이디
            password: 네이버 비밀번호

        Returns:
            로그인 성공 여부
        """
        if not self.driver:
            self._setup_driver()

        print(f"[*] 네이버 로그인 시도: {username}")
        self.driver.get(self.NAVER_LOGIN_URL)
        time.sleep(2)

        try:
            # 아이디 입력
            id_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "id"))
            )
            id_input.clear()
            id_input.send_keys(username)
            time.sleep(0.5)

            # 비밀번호 입력
            pw_input = self.driver.find_element(By.ID, "pw")
            pw_input.clear()
            pw_input.send_keys(password)
            time.sleep(0.5)

            # 로그인 버튼 클릭
            login_btn = self.driver.find_element(By.ID, "log.login")
            login_btn.click()
            time.sleep(3)

            # 로그인 성공 확인
            if "nid.naver.com" not in self.driver.current_url:
                print("[+] 로그인 성공!")
                return True
            else:
                print("[-] 로그인 실패. 아이디/비밀번호를 확인하세요.")
                # 2단계 인증 필요 여부 확인
                if "2step" in self.driver.current_url or "nidlogin" in self.driver.current_url:
                    print("[!] 2단계 인증이 필요하거나 보안 확인이 필요합니다.")
                    print("[!] 브라우저에서 직접 인증을 완료해 주세요...")
                    input("인증 완료 후 Enter를 누르세요: ")
                    return True
                return False

        except TimeoutException:
            print("[-] 로그인 페이지 로딩 타임아웃")
            return False

    def write_post(
        self,
        title: str,
        content: str,
        tags: list = None,
        category: str = None,
        publish: bool = True,
        image_paths: list = None,
    ) -> bool:
        """
        블로그 글 작성 및 게시

        Args:
            title: 글 제목
            content: 글 내용 (HTML 또는 일반 텍스트)
            tags: 태그 목록 (예: ["파이썬", "자동화"])
            category: 카테고리 이름
            publish: 게시 여부 (False면 임시저장)
            image_paths: 삽입할 이미지 파일 경로 목록 (첫 번째 이미지는 본문 상단에 삽입)

        Returns:
            성공 여부
        """
        if not self.driver:
            print("[-] 먼저 login()을 호출하세요.")
            return False

        print("[*] 블로그 글쓰기 페이지로 이동 중...")
        self.driver.get(self.NAVER_BLOG_WRITE_URL)
        time.sleep(3)

        try:
            # 글쓰기 에디터 iframe으로 전환
            self._switch_to_editor()

            # 제목 입력
            print(f"[*] 제목 입력: {title}")
            self._input_title(title)

            # 이미지 삽입 (본문 입력 전)
            if image_paths:
                print(f"[*] 이미지 삽입 중... ({len(image_paths)}개)")
                for img_path in image_paths:
                    self._insert_image(img_path)

            # 본문 입력
            print("[*] 본문 입력 중...")
            self._input_content(content)

            # 에디터 iframe 탈출
            self.driver.switch_to.default_content()

            # 태그 입력
            if tags:
                print(f"[*] 태그 입력: {tags}")
                self._input_tags(tags)

            # 카테고리 설정
            if category:
                print(f"[*] 카테고리 설정: {category}")
                self._set_category(category)

            # 게시 또는 임시저장
            if publish:
                return self._publish_post()
            else:
                return self._save_draft()

        except Exception as e:
            print(f"[-] 글쓰기 중 오류 발생: {e}")
            return False

    def _switch_to_editor(self):
        """스마트 에디터 iframe으로 전환"""
        try:
            # 메인 에디터 영역 대기
            self.wait.until(
                EC.frame_to_be_available_and_switch_to_it(
                    (By.CSS_SELECTOR, "iframe#mainFrame")
                )
            )
            time.sleep(2)
        except TimeoutException:
            # iframe이 없는 경우 (새 에디터 UI)
            pass

    def _input_title(self, title: str):
        """제목 입력"""
        selectors = [
            "input.se-title-input",
            "input[placeholder*='제목']",
            ".se-title-input input",
            "#title",
            "input[name='title']",
        ]
        for selector in selectors:
            try:
                title_input = self.wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                title_input.click()
                time.sleep(0.5)
                title_input.send_keys(Keys.CONTROL + "a")
                title_input.send_keys(title)
                time.sleep(0.5)
                return
            except (TimeoutException, NoSuchElementException):
                continue

        # XPath로 시도
        try:
            title_area = self.driver.find_element(
                By.XPATH, "//div[contains(@class,'title')]//input"
            )
            title_area.click()
            title_area.send_keys(title)
        except NoSuchElementException:
            print("[!] 제목 입력 필드를 찾을 수 없습니다.")

    def _insert_image(self, image_path: str):
        """
        에디터에 이미지 삽입

        SmartEditor One (SE3/SE4)의 이미지 업로드 기능을 사용합니다.
        """
        abs_path = os.path.abspath(image_path)
        if not os.path.exists(abs_path):
            print(f"[!] 이미지 파일 없음: {abs_path}")
            return

        print(f"[*] 이미지 업로드: {abs_path}")

        # 에디터 영역에서 이미지 버튼 찾기
        image_btn_selectors = [
            "button[data-action='photo']",
            "button.se-toolbar-button-image",
            ".se-toolbar__item-image button",
            "button[title='사진']",
            "button[title='이미지']",
            ".toolbar_item button[data-log-action='photo']",
            "//button[contains(@title, '사진') or contains(@title, '이미지')]",
        ]

        clicked = False
        for selector in image_btn_selectors:
            try:
                if selector.startswith("//"):
                    btn = self.driver.find_element(By.XPATH, selector)
                else:
                    btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                self.driver.execute_script("arguments[0].click();", btn)
                clicked = True
                time.sleep(1.5)
                break
            except NoSuchElementException:
                continue

        if not clicked:
            # JavaScript로 숨겨진 파일 input에 직접 경로 설정 시도
            print("[!] 이미지 버튼을 찾을 수 없습니다. 파일 input 직접 접근 시도...")
            self._upload_image_via_file_input(abs_path)
            return

        # 이미지 업로드 팝업/다이얼로그에서 파일 input 찾기
        self._upload_image_via_file_input(abs_path)

    def _upload_image_via_file_input(self, abs_path: str):
        """파일 input 엘리먼트를 통해 이미지 업로드"""
        file_input_selectors = [
            "input[type='file'][accept*='image']",
            "input[type='file']",
            "#photoInputFile",
            "input.se-file-input",
        ]

        for selector in file_input_selectors:
            try:
                # 숨겨진 파일 input도 접근 가능하도록 처리
                file_inputs = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for file_input in file_inputs:
                    try:
                        # display:none 이어도 send_keys 가능
                        file_input.send_keys(abs_path)
                        time.sleep(3)  # 업로드 대기
                        print(f"[+] 이미지 업로드 완료")

                        # 확인/삽입 버튼 클릭
                        confirm_selectors = [
                            "button.se-modal-btn-confirm",
                            "button[data-action='insert']",
                            "//button[contains(text(), '확인') or contains(text(), '삽입')]",
                        ]
                        for cs in confirm_selectors:
                            try:
                                if cs.startswith("//"):
                                    cb = self.driver.find_element(By.XPATH, cs)
                                else:
                                    cb = self.driver.find_element(By.CSS_SELECTOR, cs)
                                cb.click()
                                time.sleep(1)
                                break
                            except NoSuchElementException:
                                continue
                        return
                    except Exception:
                        continue
            except NoSuchElementException:
                continue

        print("[!] 파일 input을 찾을 수 없어 이미지 업로드를 건너뜁니다.")

    def _input_content(self, content: str):
        """본문 내용 입력"""
        # SE3 에디터 (스마트에디터 3) 처리
        se3_selectors = [
            ".se-content",
            ".se-component-content",
            "div[contenteditable='true']",
            ".se-text-paragraph",
        ]

        for selector in se3_selectors:
            try:
                content_area = self.wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                content_area.click()
                time.sleep(0.5)

                # 클립보드를 통해 내용 입력 (한글 입력 문제 방지)
                pyperclip.copy(content)
                content_area.send_keys(Keys.CONTROL + "v")
                time.sleep(1)
                return
            except (TimeoutException, NoSuchElementException):
                continue

        # iframe 내부의 에디터 시도
        try:
            editor_frames = self.driver.find_elements(By.TAG_NAME, "iframe")
            for frame in editor_frames:
                try:
                    self.driver.switch_to.frame(frame)
                    body = self.driver.find_element(By.TAG_NAME, "body")
                    body.click()
                    pyperclip.copy(content)
                    body.send_keys(Keys.CONTROL + "v")
                    time.sleep(1)
                    self.driver.switch_to.default_content()
                    return
                except Exception:
                    self.driver.switch_to.default_content()
                    continue
        except Exception:
            print("[!] 본문 입력 필드를 찾을 수 없습니다.")

    def _input_tags(self, tags: list):
        """태그 입력"""
        tag_selectors = [
            "input.tag_input",
            "input[placeholder*='태그']",
            ".tag_area input",
            "#tagText",
        ]
        for selector in tag_selectors:
            try:
                tag_input = self.driver.find_element(By.CSS_SELECTOR, selector)
                for tag in tags:
                    tag_input.send_keys(tag)
                    tag_input.send_keys(Keys.RETURN)
                    time.sleep(0.3)
                return
            except NoSuchElementException:
                continue
        print("[!] 태그 입력 필드를 찾을 수 없습니다.")

    def _set_category(self, category: str):
        """카테고리 설정"""
        try:
            category_btn = self.driver.find_element(
                By.CSS_SELECTOR, ".category_area, .categoryArea, #categorySelector"
            )
            category_btn.click()
            time.sleep(1)

            category_option = self.driver.find_element(
                By.XPATH, f"//li[contains(text(), '{category}')]"
            )
            category_option.click()
            time.sleep(0.5)
        except NoSuchElementException:
            print(f"[!] 카테고리 '{category}'를 찾을 수 없습니다.")

    def _publish_post(self) -> bool:
        """글 게시"""
        publish_selectors = [
            "button.publish_btn",
            "button[data-action='publish']",
            ".btn_publish",
            "button.btn_posting",
            "//button[contains(text(), '발행')]",
            "//button[contains(text(), '등록')]",
            "//button[contains(text(), '게시')]",
        ]

        for selector in publish_selectors:
            try:
                if selector.startswith("//"):
                    btn = self.driver.find_element(By.XPATH, selector)
                else:
                    btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                btn.click()
                time.sleep(2)

                # 게시 확인 팝업 처리
                try:
                    confirm_btn = self.wait.until(
                        EC.element_to_be_clickable(
                            (By.XPATH, "//button[contains(text(), '확인') or "
                             "contains(text(), '발행') or contains(text(), '게시')]")
                        )
                    )
                    confirm_btn.click()
                    time.sleep(2)
                except TimeoutException:
                    pass

                print("[+] 글이 성공적으로 게시되었습니다!")
                return True
            except NoSuchElementException:
                continue

        print("[-] 게시 버튼을 찾을 수 없습니다.")
        return False

    def _save_draft(self) -> bool:
        """임시 저장"""
        draft_selectors = [
            "button.btn_temp_save",
            "//button[contains(text(), '임시저장')]",
            ".btn_save",
        ]
        for selector in draft_selectors:
            try:
                if selector.startswith("//"):
                    btn = self.driver.find_element(By.XPATH, selector)
                else:
                    btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                btn.click()
                time.sleep(2)
                print("[+] 임시저장 완료!")
                return True
            except NoSuchElementException:
                continue
        print("[-] 임시저장 버튼을 찾을 수 없습니다.")
        return False

    def close(self):
        """브라우저 종료"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            print("[*] 브라우저를 종료했습니다.")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
