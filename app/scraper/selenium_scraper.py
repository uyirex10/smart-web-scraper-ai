from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from app.utils.hash import generate_hash
from app.database.db import get_db_connection
from app.utils.logger import setup_logger

logger = setup_logger()

class SeleniumScraper:
    def __init__(self):
        options = Options()
        options.add_argument("--headless")
        self.driver = webdriver.Chrome(options=options)

    def scrape_page(self, url):
        try:
            logger.info(f"Scraping URL: {url}")
            self.driver.get(url)

            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "h1"))
            )

            title = self.driver.find_element(By.TAG_NAME, "h1").text
            content = self.driver.find_element(By.TAG_NAME, "p").text

            return {"url": url, "title": title, "content": content}

        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return None

    def save_to_db(self, data):
        content_hash = generate_hash(data["content"])

        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()

                cursor.execute(
                    "SELECT id FROM scraped_content WHERE content_hash=?",
                    (content_hash,)
                )
                if cursor.fetchone():
                    logger.info("Duplicate content skipped")
                    return "duplicate"

                cursor.execute("""
                    INSERT INTO scraped_content (url, title, content, content_hash)
                    VALUES (?, ?, ?, ?)
                """, (data["url"], data["title"], data["content"], content_hash))

                logger.info("Content saved")
                return "saved"

        except Exception as e:
            logger.error(f"DB insert error: {e}")
            return "error"

    def close(self):
        self.driver.quit()