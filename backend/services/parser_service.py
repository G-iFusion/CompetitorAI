"""
Сервис для парсинга веб-страниц через Selenium Chrome
"""
import base64
import asyncio
import time
import logging
from dataclasses import dataclass
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager

from backend.config import settings

logger = logging.getLogger("competitor_monitor.parser")

MAX_PAGE_TEXT_LENGTH = 15000


@dataclass
class ParsedPageResult:
    """Результат парсинга страницы"""
    title: Optional[str] = None
    meta_description: Optional[str] = None
    page_text: Optional[str] = None
    headings: Optional[list[str]] = None
    screenshot_bytes: Optional[bytes] = None
    error: Optional[str] = None


class ParserService:
    """Парсинг веб-страниц: Chrome → скриншот + полный контент для AI"""

    def __init__(self):
        logger.info("=" * 50)
        logger.info("Инициализация Parser сервиса")
        logger.info(f"  Timeout: {settings.parser_timeout} сек")
        logger.info(f"  User-Agent: {settings.parser_user_agent[:50]}...")
        self.timeout = settings.parser_timeout
        self._executor = ThreadPoolExecutor(max_workers=2)
        logger.info("Parser сервис инициализирован ✓")
        logger.info("=" * 50)

    def _create_driver(self) -> webdriver.Chrome:
        """Запуск Chrome через Selenium"""
        logger.info("  🌐 Запуск Chrome через Selenium...")
        start_time = time.time()

        options = Options()
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(f"--user-agent={settings.parser_user_agent}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)

        logger.info(f"  ✓ Chrome запущен за {time.time() - start_time:.2f} сек")
        return driver

    def _extract_page_content(self, driver: webdriver.Chrome) -> dict:
        """Извлечь весь видимый контент страницы"""
        title = driver.title or None

        meta_description = None
        try:
            meta = driver.find_element(
                By.CSS_SELECTOR,
                'meta[name="description"], meta[property="og:description"]',
            )
            meta_description = meta.get_attribute("content")
        except Exception:
            pass

        headings = []
        for tag in ("h1", "h2", "h3"):
            for element in driver.find_elements(By.TAG_NAME, tag):
                text = element.text.strip()
                if text:
                    headings.append(f"{tag.upper()}: {text}")

        page_text = ""
        try:
            page_text = driver.find_element(By.TAG_NAME, "body").text.strip()
        except Exception as e:
            logger.debug(f"  Не удалось извлечь текст body: {e}")

        if len(page_text) > MAX_PAGE_TEXT_LENGTH:
            page_text = page_text[:MAX_PAGE_TEXT_LENGTH] + "\n...[обрезано]"

        return {
            "title": title,
            "meta_description": meta_description,
            "headings": headings or None,
            "page_text": page_text or None,
        }

    def _map_browser_error(self, error_msg: str) -> str:
        if "net::ERR_NAME_NOT_RESOLVED" in error_msg:
            return "Не удалось найти сайт по указанному адресу"
        if "net::ERR_CONNECTION_REFUSED" in error_msg:
            return "Соединение отклонено сервером"
        if "net::ERR_CONNECTION_TIMED_OUT" in error_msg:
            return "Превышено время ожидания соединения"
        return f"Ошибка браузера: {error_msg[:200]}"

    def _parse_sync(self, url: str) -> ParsedPageResult:
        """Синхронный парсинг: открыть страницу → скриншот → весь контент"""
        logger.info("=" * 50)
        logger.info(f"🔍 ПАРСИНГ САЙТА: {url}")

        driver = None
        total_start = time.time()

        try:
            driver = self._create_driver()
            driver.set_page_load_timeout(self.timeout)

            logger.info("  📄 Открытие страницы...")
            page_start = time.time()
            driver.get(url)
            logger.info(f"  ✓ Страница открыта за {time.time() - page_start:.2f} сек")

            WebDriverWait(driver, self.timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            logger.info("  ⏳ Ожидание динамического контента (2 сек)...")
            time.sleep(2)

            content = self._extract_page_content(driver)
            logger.info(f"  📌 Title: {(content['title'] or 'N/A')[:60]}...")
            logger.info(f"  📌 Заголовков: {len(content['headings'] or [])}")
            logger.info(
                f"  📌 Текст страницы: {len(content['page_text'] or '')} символов"
            )

            logger.info("  📸 Создание скриншота...")
            screenshot_start = time.time()
            screenshot_bytes = driver.get_screenshot_as_png()
            screenshot_kb = len(screenshot_bytes) / 1024
            logger.info(
                f"  ✓ Скриншот создан за {time.time() - screenshot_start:.2f} сек "
                f"({screenshot_kb:.1f} KB)"
            )

            logger.info(f"  ✅ ПАРСИНГ ЗАВЕРШЁН за {time.time() - total_start:.2f} сек")
            logger.info("=" * 50)

            return ParsedPageResult(
                title=content["title"],
                meta_description=content["meta_description"],
                page_text=content["page_text"],
                headings=content["headings"],
                screenshot_bytes=screenshot_bytes,
            )

        except TimeoutException:
            logger.error(f"  ✗ TIMEOUT за {time.time() - total_start:.2f} сек")
            logger.error("=" * 50)
            return ParsedPageResult(error="Превышено время ожидания загрузки страницы")

        except WebDriverException as e:
            error_msg = str(e)
            logger.error(f"  ✗ WebDriver ошибка: {error_msg[:200]}")
            logger.error("=" * 50)
            return ParsedPageResult(error=self._map_browser_error(error_msg))

        except Exception as e:
            logger.error(f"  ✗ Ошибка: {e}")
            logger.error("=" * 50)
            return ParsedPageResult(
                error=f"Ошибка при загрузке страницы: {str(e)[:200]}"
            )

        finally:
            if driver:
                try:
                    driver.quit()
                except Exception as e:
                    logger.warning(f"  Ошибка при закрытии браузера: {e}")

    async def parse_url(self, url: str) -> ParsedPageResult:
        """Асинхронный парсинг URL через Chrome"""
        if not url.startswith(("http://", "https://")):
            original_url = url
            url = "https://" + url
            logger.info(f"  URL дополнен протоколом: {original_url} -> {url}")

        logger.info(f"🚀 Запуск парсинга: {url}")
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._executor, self._parse_sync, url)

    def screenshot_to_base64(self, screenshot_bytes: bytes) -> str:
        """Конвертировать скриншот в base64"""
        return base64.b64encode(screenshot_bytes).decode("utf-8")

    async def close(self):
        logger.info("Закрытие Parser сервиса...")
        self._executor.shutdown(wait=False)
        logger.info("Parser сервис закрыт ✓")


logger.info("Создание глобального экземпляра Parser сервиса...")
parser_service = ParserService()
