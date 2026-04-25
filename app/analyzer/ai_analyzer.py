import subprocess
import json
from config import MODEL_NAME, MAX_RETRIES
from app.database.db import get_db_connection
from app.utils.logger import setup_logger

logger = setup_logger()


# HELPER: Normalize Sentiment
def normalize_sentiment(sentiment):
    sentiment = str(sentiment).lower()

    if "positive" in sentiment:
        return "positive"
    elif "negative" in sentiment:
        return "negative"
    else:
        return "neutral"


# AI ANALYSIS
def analyze_batch(items):
    results = []

    for content_id, content in items:
        try:
            logger.info(f"Analyzing content_id={content_id}")

            prompt = f"""
            You are an AI analyst.

            Return ONLY valid JSON in this exact format:

            {{
              "summary": "...",
              "sentiment": "positive" | "neutral" | "negative",
              "insights": ["short bullet insight"],
              "topics": ["one word topics"],
              "keywords": ["important keywords"]
            }}

            Rules:
            - Sentiment MUST be one of: positive, neutral, negative
            - Insights must be concise and business-relevant
            - No explanations outside JSON

            Article:
            {content[:800]}
            """

            response = subprocess.run(
                ["ollama", "run", MODEL_NAME],
                input=prompt,
                capture_output=True,
                timeout=120,
                encoding="utf-8",
                errors="ignore"
            )

            raw_output = response.stdout.strip()

            # Try parsing safely
            try:
                parsed = json.loads(raw_output)

            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON for content_id={content_id}")
                logger.debug(f"Raw output: {raw_output[:200]}")

                handle_failure(content_id, "Invalid JSON response")
                continue

            # Normalize sentiment
            parsed["sentiment"] = normalize_sentiment(parsed.get("sentiment", ""))

            parsed["content_id"] = content_id
            results.append(parsed)

        except subprocess.TimeoutExpired:
            logger.error(f"Timeout during AI analysis for {content_id}")
            handle_failure(content_id, "Timeout")

        except Exception as e:
            logger.error(f"AI analysis failed for {content_id}: {e}")
            handle_failure(content_id, str(e))

    return results


# FAILURE HANDLING (RETRY SYSTEM)
def handle_failure(content_id, error):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE scraped_content
                SET 
                    retry_count = retry_count + 1,
                    last_error = ?,
                    status = CASE
                        WHEN retry_count + 1 >= ? THEN 'failed'
                        ELSE 'pending'
                    END
                WHERE id = ?
            """, (error, MAX_RETRIES, content_id))

            logger.warning(f"Retry scheduled for content_id={content_id}")

    except Exception as e:
        logger.error(f"Failed to update retry state: {e}")


# SAVE RESULTS
def save_structured_results(results):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            for r in results:
                cursor.execute("""
                    INSERT INTO analysis_results 
                    (content_id, summary, sentiment, insights)
                    VALUES (?, ?, ?, ?)
                """, (
                    r["content_id"],
                    r.get("summary", ""),
                    r.get("sentiment", ""),
                    ", ".join(r.get("insights", []))
                ))

                cursor.execute("""
                    UPDATE scraped_content
                    SET status = 'completed'
                    WHERE id = ?
                """, (r["content_id"],))

            logger.info(f"Saved {len(results)} analysis results")

    except Exception as e:
        logger.error(f"Error saving results: {e}")