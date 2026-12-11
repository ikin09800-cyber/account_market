
import aiosqlite
from pathlib import Path
from contextlib import asynccontextmanager
from config import DB_PATH


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    telegram_id INTEGER PRIMARY KEY,
    username TEXT,
    full_name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    title TEXT NOT NULL,
    photo_file_id TEXT,
    description TEXT NOT NULL,
    price REAL NOT NULL CHECK(price >= 0),
    available INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(telegram_id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    product_title TEXT NOT NULL,
    price REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    admin_note TEXT
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
"""

DEFAULT_CATEGORIES = [
    "TikTok",
    "Standoff 2",
    "Counter-Strike 2",
    "Steam",
    "Instagram",
    "YouTube",
    "Другие товары"
]


@asynccontextmanager
async def connect():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

    db = await aiosqlite.connect(DB_PATH, timeout=30)
    db.row_factory = aiosqlite.Row

    try:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.execute("PRAGMA journal_mode = WAL")
        yield db
    finally:
        await db.close()


async def init_db():
    async with connect() as db:
        await db.executescript(SCHEMA)

        for name in DEFAULT_CATEGORIES:
            await db.execute(
                "INSERT OR IGNORE INTO categories(name) VALUES(?)",
                (name,)
            )

        await db.commit()


async def execute(query, params=()):
    async with connect() as db:
        cursor = await db.execute(query, params)
        await db.commit()
        return cursor.lastrowid


async def fetchone(query, params=()):
    async with connect() as db:
        cursor = await db.execute(query, params)
        return await cursor.fetchone()


async def fetchall(query, params=()):
    async with connect() as db:
        cursor = await db.execute(query, params)
        return await cursor.fetchall()


async def register_user(user):
    await execute(
        """
        INSERT INTO users(telegram_id, username, full_name)
        VALUES(?,?,?)
        ON CONFLICT(telegram_id)
        DO UPDATE SET
            username=excluded.username,
            full_name=excluded.full_name
        """,
        (user.id, user.username, user.full_name)
    )


async def create_order(user_id, product_id):
    async with connect() as db:
        await db.execute("BEGIN IMMEDIATE")

        cursor = await db.execute(
            """
            SELECT id, title, price, available
            FROM products
            WHERE id=?
            """,
            (product_id,)
        )

        product = await cursor.fetchone()

        if not product or not product["available"]:
            await db.rollback()
            return None, "unavailable"

        cursor = await db.execute(
            """
            SELECT id
            FROM orders
            WHERE user_id=?
            AND product_id=?
            AND status NOT IN ('completed','cancelled')
            AND created_at >= datetime('now','-60 seconds')
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, product_id)
        )

        duplicate = await cursor.fetchone()

        if duplicate:
            await db.rollback()
            return duplicate["id"], "duplicate"

        cursor = await db.execute(
            """
            INSERT INTO orders(user_id, product_id, product_title, price)
            VALUES(?,?,?,?)
            """,
            (
                user_id,
                product_id,
                product["title"],
                product["price"]
            )
        )

        await db.commit()
        return cursor.lastrowid, "created"
