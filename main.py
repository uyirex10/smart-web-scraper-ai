from app.scraper.selenium_scraper import SeleniumScraper
from app.queue.worker import fetch_pending_items
from app.analyzer.ai_analyzer import analyze_batch, save_structured_results
from app.database.models import create_tables
from app.utils.logger import setup_logger
from app.reports.report_generator import generate_report
from config import BATCH_SIZE

logger = setup_logger()


def run_pipeline(urls):
    logger.info("Pipeline started")

    scraper = SeleniumScraper()

    # STEP 1: SCRAPING PHASE
    for url in urls:
        try:
            data = scraper.scrape_page(url)

            if data:
                result = scraper.save_to_db(data)

                if result == "duplicate":
                    logger.info(f"Duplicate skipped: {url}")
                elif result == "saved":
                    logger.info(f"Saved: {url}")
                else:
                    logger.warning(f"Unknown result for: {url}")

        except Exception as e:
            logger.error(f"Error processing URL {url}: {e}")

    scraper.close()

    # STEP 2: AI PROCESSING
    while True:
        try:
            items = fetch_pending_items(BATCH_SIZE)

            if not items:
                logger.info("No pending items left")
                break

            logger.info(f"Processing batch of {len(items)} items")

            results = analyze_batch(items)

            if results:
                save_structured_results(results)
                logger.info("Batch processed successfully")

        except Exception as e:
            logger.error(f"Error in processing loop: {e}")

    # STEP 3: REPORT GENERATION
    try:
        report = generate_report()

        logger.info("Report Generated:")
        print("\n" + report)

    except Exception as e:
        logger.error(f"Error generating report: {e}")

    logger.info("Pipeline completed")


if __name__ == "__main__":
    try:
        logger.info("Initializing system...")

        create_tables()

        urls = [
            "https://quotes.toscrape.com/page/1",
            "https://quotes.toscrape.com/page/2",
            "https://books.toscrape.com/catalogue/page-2.html"
        ]

        run_pipeline(urls)

    except Exception as e:
        logger.critical(f"Critical failure: {e}")