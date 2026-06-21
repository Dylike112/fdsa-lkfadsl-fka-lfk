import aiosqlite
import random
import os

DB_NAME = "bot.db"


# ───────── INIT ─────────
async def create_db():
    async with aiosqlite.connect(DB_NAME) as db:

        # USERS
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            requests INTEGER DEFAULT 0
        )
        """)

        # VIDEOS (основная таблица)
        await db.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            code TEXT PRIMARY KEY,
            title TEXT,
            file_id TEXT,
            views INTEGER DEFAULT 0
        )
        """)

        # FAVS
        await db.execute("""
        CREATE TABLE IF NOT EXISTS favorites (
            user_id INTEGER,
            code TEXT,
            PRIMARY KEY (user_id, code)
        )
        """)

        await db.commit()

        # 🔥 МИГРАЦИИ (добавляем active если его нет)
        await safe_add_column(db, "videos", "active", "INTEGER DEFAULT 1")


# ───────── MIGRATION SYSTEM ─────────
async def safe_add_column(db, table, column, column_def):
    cur = await db.execute(f"PRAGMA table_info({table})")
    columns = await cur.fetchall()

    existing = [c[1] for c in columns]

    if column not in existing:
        await db.execute(f"""
        ALTER TABLE {table}
        ADD COLUMN {column} {column_def}
        """)
        await db.commit()


# ───────── VIDEOS ─────────
async def add_video(code, title, file_id):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        INSERT OR REPLACE INTO videos (code, title, file_id, views, active)
        VALUES (?, ?, ?, 0, 1)
        """, (code, title, file_id))
        await db.commit()


async def get_video(code):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("""
        SELECT title, file_id
        FROM videos
        WHERE code=? AND active=1
        """, (code,))
        return await cur.fetchone()


async def add_view(code):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        UPDATE videos SET views = views + 1 WHERE code=?
        """, (code,))
        await db.commit()


async def get_random_video():
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("""
        SELECT title, file_id
        FROM videos
        WHERE active=1
        ORDER BY RANDOM()
        LIMIT 1
        """)
        return await cur.fetchone()


async def get_top_videos():
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("""
        SELECT code, title, views
        FROM videos
        WHERE active=1
        ORDER BY views DESC
        """)
        return await cur.fetchall()


async def delete_video(code):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        UPDATE videos
        SET active = 0
        WHERE code=?
        """, (code,))
        await db.commit()


# ───────── FAVORITES ─────────
async def add_favorite(user_id, code):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        INSERT OR IGNORE INTO favorites VALUES (?, ?)
        """, (user_id, code))
        await db.commit()


async def remove_favorite(user_id, code):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        DELETE FROM favorites
        WHERE user_id=? AND code=?
        """, (user_id, code))
        await db.commit()


async def get_favorites(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("""
        SELECT code FROM favorites WHERE user_id=?
        """, (user_id,))
        rows = await cur.fetchall()
        return [r[0] for r in rows]


async def clean_favorites():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        DELETE FROM favorites
        WHERE code NOT IN (SELECT code FROM videos)
        """)
        await db.commit()


# ───────── REQUESTS ─────────
async def add_request(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        INSERT INTO users (user_id, requests)
        VALUES (?, 1)
        ON CONFLICT(user_id) DO UPDATE SET requests = requests + 1
        """, (user_id,))
        await db.commit()


async def get_requests(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("""
        SELECT requests FROM users WHERE user_id=?
        """, (user_id,))
        row = await cur.fetchone()
        return row[0] if row else 0