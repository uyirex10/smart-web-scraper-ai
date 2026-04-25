from app.database.db import get_db_connection
from app.utils.logger import setup_logger
from collections import Counter

logger = setup_logger()


def fetch_all_analysis():
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT summary, sentiment, insights
            FROM analysis_results
        """)

        return cursor.fetchall()


def sentiment_distribution(rows):
    sentiments = [row[1] for row in rows]
    return dict(Counter(sentiments))


def extract_trends(rows):
    insight_counter = Counter()

    for row in rows:
        insights = row[2].split(",")
        for insight in insights:
            insight = insight.strip().lower()
            if insight:
                insight_counter[insight] += 1

    return insight_counter.most_common(10)


def top_insights(rows):
    insights = []

    for row in rows:
        insights.extend(row[2].split(","))

    return Counter([i.strip() for i in insights]).most_common(5)


def generate_report():
    rows = fetch_all_analysis()

    if not rows:
        logger.info("No data available for report")
        return "No data available."

    sentiment_stats = sentiment_distribution(rows)
    trends = extract_trends(rows)
    top = top_insights(rows)

    report = "\n=== COMPETITIVE INTELLIGENCE REPORT ===\n\n"

    report += "📊 Sentiment Overview:\n"
    for k, v in sentiment_stats.items():
        report += f"- {k.capitalize()}: {v}\n"

    report += "\n🔥 Top Trends:\n"
    for trend, count in trends:
        report += f"- {trend} ({count} mentions)\n"

    report += "\n💡 Key Insights:\n"
    for insight, count in top:
        report += f"- {insight} ({count})\n"

    logger.info("Report generated successfully")
    return report