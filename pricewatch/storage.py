"""价格数据持久化 — SQLite 存储"""

import sqlite3
import json
import os
from datetime import datetime, date
from typing import Optional

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
DB_PATH = os.path.join(DB_DIR, "pricewatch.db")


def _get_db() -> sqlite3.Connection:
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=3000")
    _migrate(conn)
    return conn


def _migrate(conn: sqlite3.Connection):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS price_records (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id  TEXT NOT NULL,
            title       TEXT NOT NULL,
            platform    TEXT NOT NULL,
            price       REAL NOT NULL,
            currency    TEXT NOT NULL DEFAULT 'CNY',
            url         TEXT,
            shop_name   TEXT,
            image_url   TEXT,
            created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            UNIQUE(product_id, platform, created_at)
        );
        CREATE TABLE IF NOT EXISTS product_watchlist (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id  TEXT NOT NULL,
            title       TEXT NOT NULL,
            platform    TEXT NOT NULL,
            url         TEXT,
            target_price REAL,
            enabled     INTEGER NOT NULL DEFAULT 1,
            created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            UNIQUE(product_id, platform)
        );
        CREATE INDEX IF NOT EXISTS idx_price_records_product
            ON price_records(product_id, platform);
        CREATE INDEX IF NOT EXISTS idx_price_records_time
            ON price_records(created_at);
    """)


# ── 价格记录 ──


def save_price(product_id: str, title: str, platform: str,
               price: float, url: str = "", shop_name: str = "",
               image_url: str = "") -> bool:
    """保存一条价格记录"""
    conn = _get_db()
    try:
        conn.execute("""
            INSERT OR IGNORE INTO price_records
                (product_id, title, platform, price, url, shop_name, image_url)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (product_id, title, platform, price, url, shop_name, image_url))
        conn.commit()
        return conn.total_changes > 0
    finally:
        conn.close()


def get_price_history(product_id: str, platform: str,
                      days: int = 30) -> list[dict]:
    """获取某个商品的价格历史"""
    conn = _get_db()
    try:
        rows = conn.execute("""
            SELECT price, created_at
            FROM price_records
            WHERE product_id = ? AND platform = ?
              AND created_at >= datetime('now', ? || ' days', 'localtime')
            ORDER BY created_at ASC
        """, (product_id, platform, f"-{days}")).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def search_history(keyword: str, limit: int = 20) -> list[dict]:
    """搜索最近比价过的商品"""
    conn = _get_db()
    try:
        rows = conn.execute("""
            SELECT product_id, title, platform, price, url, shop_name,
                   MIN(created_at) as first_seen,
                   MAX(created_at) as last_seen
            FROM price_records
            WHERE title LIKE ?
            GROUP BY product_id, platform
            ORDER BY last_seen DESC
            LIMIT ?
        """, (f"%{keyword}%", limit)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ── 监控列表 ──


def add_watch(product_id: str, title: str, platform: str,
              url: str = "", target_price: float | None = None) -> bool:
    """添加到监控列表"""
    conn = _get_db()
    try:
        conn.execute("""
            INSERT OR REPLACE INTO product_watchlist
                (product_id, title, platform, url, target_price)
            VALUES (?, ?, ?, ?, ?)
        """, (product_id, title, platform, url, target_price))
        conn.commit()
        return True
    finally:
        conn.close()


def remove_watch(product_id: str, platform: str) -> bool:
    """从监控列表移除"""
    conn = _get_db()
    try:
        cur = conn.execute(
            "DELETE FROM product_watchlist WHERE product_id=? AND platform=?",
            (product_id, platform))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def list_watches(enabled_only: bool = True) -> list[dict]:
    """列出所有监控商品"""
    conn = _get_db()
    try:
        if enabled_only:
            rows = conn.execute(
                "SELECT * FROM product_watchlist WHERE enabled=1 ORDER BY created_at DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM product_watchlist ORDER BY created_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def check_price_drops() -> list[dict]:
    """检查是否有商品降价到目标价以下"""
    conn = _get_db()
    try:
        rows = conn.execute("""
            SELECT w.*, r.price as current_price,
                   (SELECT price FROM price_records
                    WHERE product_id=w.product_id AND platform=w.platform
                    ORDER BY created_at DESC LIMIT 1 OFFSET 1
                   ) as prev_price
            FROM product_watchlist w
            JOIN price_records r ON r.product_id=w.product_id
                AND r.platform=w.platform
                AND r.created_at = (
                    SELECT MAX(created_at) FROM price_records
                    WHERE product_id=w.product_id AND platform=w.platform
                )
            WHERE w.enabled=1
              AND w.target_price IS NOT NULL
              AND r.price <= w.target_price
        """).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
