
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


# =====================================================
# DATABASE CONFIGURATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "novafind.db"


def now_utc():
    """Return current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def get_connection():
    """
    Create a database connection.

    Automatically commits successful operations,
    rolls back failed operations and closes the connection.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =====================================================
# DATABASE INITIALIZATION
# =====================================================

def init_db():
    """
    Initialize database tables without deleting
    existing records or resetting the database.
    """

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS wishlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visitor_id TEXT NOT NULL,
                product_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(visitor_id, product_id)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS user_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visitor_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                product_id TEXT,
                query TEXT,
                category TEXT,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_wishlist_visitor
            ON wishlist(visitor_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_visitor
            ON user_events(visitor_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_type
            ON user_events(event_type)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_created
            ON user_events(created_at)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_product
            ON user_events(product_id)
        """)


# =====================================================
# WISHLIST OPERATIONS
# =====================================================

def add_to_wishlist(visitor_id, product_id):
    """Save a product to a visitor's wishlist."""

    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO wishlist (
                visitor_id,
                product_id,
                created_at
            )
            VALUES (?, ?, ?)
            """,
            (
                str(visitor_id),
                str(product_id),
                now_utc()
            )
        )


def remove_from_wishlist(visitor_id, product_id):
    """Remove a product from a visitor's wishlist."""

    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM wishlist
            WHERE visitor_id = ?
            AND product_id = ?
            """,
            (
                str(visitor_id),
                str(product_id)
            )
        )


def get_wishlist_ids(visitor_id):
    """Return saved product IDs and timestamps."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                product_id,
                created_at
            FROM wishlist
            WHERE visitor_id = ?
            ORDER BY created_at DESC
            """,
            (str(visitor_id),)
        ).fetchall()

    return [dict(row) for row in rows]


# =====================================================
# USER EVENT TRACKING
# =====================================================

def log_event(
    visitor_id,
    event_type,
    product_id=None,
    query=None,
    category=None
):
    """Record a user activity event."""

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO user_events (
                visitor_id,
                event_type,
                product_id,
                query,
                category,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                str(visitor_id),
                str(event_type),
                str(product_id) if product_id is not None else None,
                str(query) if query is not None else None,
                str(category) if category is not None else None,
                now_utc()
            )
        )


# =====================================================
# RECENT USER ACTIVITY
# =====================================================

def get_recent_activity(visitor_id, limit=100):
    """
    Fetch recent events for personalized recommendations.

    Returns a list of dictionaries containing:
    event_type, product_id, query, category, created_at.
    """

    safe_limit = max(1, min(int(limit), 1000))

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                event_type,
                product_id,
                query,
                category,
                created_at
            FROM user_events
            WHERE visitor_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (
                str(visitor_id),
                safe_limit
            )
        ).fetchall()

    return [dict(row) for row in rows]


# =====================================================
# ANALYTICS
# =====================================================

def get_analytics(visitor_id=None):
    """
    Generate dashboard analytics.

    Supports both global analytics and
    visitor-specific analytics.
    """

    where_clause = ""
    params = ()

    if visitor_id:
        where_clause = "WHERE visitor_id = ?"
        params = (str(visitor_id),)

    with get_connection() as connection:

        # -------------------------------------------------
        # Overall event statistics
        # -------------------------------------------------

        totals = connection.execute(
            f"""
            SELECT
                COUNT(*) AS total_events,

                SUM(CASE
                    WHEN event_type = 'search' THEN 1
                    ELSE 0
                END) AS total_searches,

                SUM(CASE
                    WHEN event_type = 'product_view' THEN 1
                    ELSE 0
                END) AS total_product_views,

                SUM(CASE
                    WHEN event_type = 'product_click' THEN 1
                    ELSE 0
                END) AS total_product_clicks,

                SUM(CASE
                    WHEN event_type = 'recommendation_click' THEN 1
                    ELSE 0
                END) AS recommendation_clicks

            FROM user_events
            {where_clause}
            """,
            params
        ).fetchone()

        # -------------------------------------------------
        # Top search queries
        # -------------------------------------------------

        top_queries = connection.execute(
            f"""
            SELECT
                query,
                COUNT(*) AS search_count
            FROM user_events
            {where_clause + " AND" if where_clause else "WHERE"}
                event_type = 'search'
                AND query IS NOT NULL
                AND TRIM(query) != ''
            GROUP BY query
            ORDER BY search_count DESC
            LIMIT 10
            """,
            params
        ).fetchall()

        # -------------------------------------------------
        # Category distribution
        # -------------------------------------------------

        categories = connection.execute(
            f"""
            SELECT
                category,
                COUNT(*) AS total_events
            FROM user_events
            {where_clause + " AND" if where_clause else "WHERE"}
                category IS NOT NULL
                AND TRIM(category) != ''
            GROUP BY category
            ORDER BY total_events DESC
            LIMIT 10
            """,
            params
        ).fetchall()

        # -------------------------------------------------
        # Top interacting products
        # -------------------------------------------------

        top_products = connection.execute(
            f"""
            SELECT
                product_id,
                COUNT(*) AS total_interactions,

                SUM(CASE
                    WHEN event_type = 'product_view' THEN 1
                    ELSE 0
                END) AS views,

                SUM(CASE
                    WHEN event_type = 'product_click' THEN 1
                    ELSE 0
                END) AS clicks,

                SUM(CASE
                    WHEN event_type = 'recommendation_click' THEN 1
                    ELSE 0
                END) AS recommendation_clicks

            FROM user_events
            {where_clause + " AND" if where_clause else "WHERE"}
                product_id IS NOT NULL
            GROUP BY product_id
            ORDER BY total_interactions DESC
            LIMIT 10
            """,
            params
        ).fetchall()

        # -------------------------------------------------
        # Last 7 days activity
        # -------------------------------------------------

        daily_where = "WHERE DATE(created_at) >= DATE('now', '-6 days')"
        daily_params = ()

        if visitor_id:
            daily_where += " AND visitor_id = ?"
            daily_params = (str(visitor_id),)

        daily_activity = connection.execute(
            f"""
            SELECT
                DATE(created_at) AS date,
                COUNT(*) AS total_events,

                SUM(CASE
                    WHEN event_type = 'search' THEN 1
                    ELSE 0
                END) AS searches,

                SUM(CASE
                    WHEN event_type = 'product_view' THEN 1
                    ELSE 0
                END) AS product_views,

                SUM(CASE
                    WHEN event_type = 'recommendation_click' THEN 1
                    ELSE 0
                END) AS recommendation_clicks

            FROM user_events
            {daily_where}
            GROUP BY DATE(created_at)
            ORDER BY date ASC
            """,
            daily_params
        ).fetchall()

        # -------------------------------------------------
        # Event type distribution
        # -------------------------------------------------

        event_distribution = connection.execute(
            f"""
            SELECT
                event_type,
                COUNT(*) AS count
            FROM user_events
            {where_clause}
            GROUP BY event_type
            ORDER BY count DESC
            """,
            params
        ).fetchall()

        # -------------------------------------------------
        # Wishlist count
        # -------------------------------------------------

        if visitor_id:
            wishlist_count = connection.execute(
                """
                SELECT COUNT(*) AS count
                FROM wishlist
                WHERE visitor_id = ?
                """,
                (str(visitor_id),)
            ).fetchone()["count"]

        else:
            wishlist_count = connection.execute(
                """
                SELECT COUNT(*) AS count
                FROM wishlist
                """
            ).fetchone()["count"]

    return {
        "total_events": totals["total_events"] or 0,
        "total_searches": totals["total_searches"] or 0,
        "total_product_views": totals["total_product_views"] or 0,
        "total_product_clicks": totals["total_product_clicks"] or 0,
        "recommendation_clicks": totals["recommendation_clicks"] or 0,
        "wishlist_count": wishlist_count,
        "top_queries": [dict(row) for row in top_queries],
        "category_distribution": [dict(row) for row in categories],
        "top_products": [dict(row) for row in top_products],
        "daily_activity": [dict(row) for row in daily_activity],
        "event_distribution": [dict(row) for row in event_distribution]
    }
