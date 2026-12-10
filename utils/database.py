import aiomysql
import aiosqlite
import json
import os
import asyncio

with open('config.json', encoding="utf-8") as f:
    config = json.load(f)

db_config = config.get('DATABASE', {})

CREATE_TABLES_SQL = [
    """CREATE TABLE IF NOT EXISTS server_settings (
        setting_key VARCHAR(128) PRIMARY KEY,
        setting_value TEXT
    );""",
    """CREATE TABLE IF NOT EXISTS sanctions (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id VARCHAR(64) NOT NULL,
        guild_id VARCHAR(64) NOT NULL,
        moderator_id VARCHAR(64) NOT NULL,
        type VARCHAR(32) NOT NULL,
        reason TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        active INT DEFAULT 1
    );""",
    """CREATE TABLE IF NOT EXISTS staff_members (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id VARCHAR(64) NOT NULL UNIQUE,
        guild_id VARCHAR(64) NOT NULL,
        role VARCHAR(64) NOT NULL,
        mentor_id VARCHAR(64),
        joined_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );""",
    """CREATE TABLE IF NOT EXISTS staff_absences (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id VARCHAR(64) NOT NULL,
        start_date VARCHAR(64) NOT NULL,
        end_date VARCHAR(64) NOT NULL,
        reason TEXT,
        status VARCHAR(32) DEFAULT 'PENDING',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );""",
    """CREATE TABLE IF NOT EXISTS staff_notes (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id VARCHAR(64) NOT NULL,
        author_id VARCHAR(64) NOT NULL,
        note TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );""",
    """CREATE TABLE IF NOT EXISTS alt_accounts (
        id INT AUTO_INCREMENT PRIMARY KEY,
        primary_user_id VARCHAR(64) NOT NULL,
        alt_user_id VARCHAR(64) NOT NULL,
        linked_by VARCHAR(64) NOT NULL,
        type VARCHAR(32) DEFAULT 'OFFICIAL',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );""",
    """CREATE TABLE IF NOT EXISTS tickets (
        id INT AUTO_INCREMENT PRIMARY KEY,
        ticket_channel_id VARCHAR(64) NOT NULL,
        guild_id VARCHAR(64) NOT NULL,
        user_id VARCHAR(64) NOT NULL,
        claimed_by VARCHAR(64),
        subject TEXT,
        status VARCHAR(32) DEFAULT 'OPEN',
        transcript_url TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        closed_at DATETIME
    );""",
    """CREATE TABLE IF NOT EXISTS rss_feeds (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(128) NOT NULL,
        url VARCHAR(512) NOT NULL,
        type VARCHAR(32) DEFAULT 'RSS',
        target_channel_id VARCHAR(64) NOT NULL,
        keywords_include TEXT,
        keywords_exclude TEXT,
        active INT DEFAULT 1
    );""",
    """CREATE TABLE IF NOT EXISTS rss_articles (
        id INT AUTO_INCREMENT PRIMARY KEY,
        feed_id INT NOT NULL,
        guid VARCHAR(255),
        title VARCHAR(255) NOT NULL,
        link VARCHAR(512) NOT NULL,
        status VARCHAR(32) DEFAULT 'APPROVED',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );""",
    """CREATE TABLE IF NOT EXISTS daily_algo (
        id INT AUTO_INCREMENT PRIMARY KEY,
        title VARCHAR(255) NOT NULL,
        description TEXT NOT NULL,
        difficulty VARCHAR(32) DEFAULT 'EASY',
        date VARCHAR(32) NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );""",
    """CREATE TABLE IF NOT EXISTS daily_algo_submissions (
        id INT AUTO_INCREMENT PRIMARY KEY,
        algo_id INT NOT NULL,
        user_id VARCHAR(64) NOT NULL,
        code TEXT NOT NULL,
        score INT DEFAULT 10,
        status VARCHAR(32) DEFAULT 'ACCEPTED',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );""",
    """CREATE TABLE IF NOT EXISTS bot_crashes (
        id INT AUTO_INCREMENT PRIMARY KEY,
        error_type VARCHAR(128) NOT NULL,
        error_message TEXT,
        stack_trace TEXT,
        cog_name VARCHAR(64),
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    );""",
    """CREATE TABLE IF NOT EXISTS scheduled_embeds (
        id INT AUTO_INCREMENT PRIMARY KEY,
        channel_id VARCHAR(64) NOT NULL,
        title VARCHAR(255) NOT NULL,
        description TEXT NOT NULL,
        color VARCHAR(32) DEFAULT '1D4ED8',
        ping_role_id VARCHAR(64),
        scheduled_at DATETIME NOT NULL,
        status VARCHAR(32) DEFAULT 'PENDING',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );""",
    """CREATE TABLE IF NOT EXISTS auto_responses (
        id INT AUTO_INCREMENT PRIMARY KEY,
        trigger_word VARCHAR(255) NOT NULL,
        response_text TEXT NOT NULL,
        is_exact INT DEFAULT 0
    );""",
    """CREATE TABLE IF NOT EXISTS scheduled_announcements (
        id INT AUTO_INCREMENT PRIMARY KEY,
        channel_id VARCHAR(64) NOT NULL,
        message TEXT,
        embed_json TEXT,
        scheduled_at DATETIME NOT NULL,
        sent INT DEFAULT 0
    );"""
]

class Database:
    _pool = None
    _use_sqlite = False
    _sqlite_db_path = "packages/database/dayhosting.sqlite"

    @classmethod
    async def get_pool(cls):
        if cls._use_sqlite:
            return None
        if cls._pool is None:
            try:
                cls._pool = await aiomysql.create_pool(
                    host=db_config.get('HOST', 'localhost'),
                    port=db_config.get('PORT', 3306),
                    user=db_config.get('USER', 'root'),
                    password=db_config.get('PASS', ''),
                    db=db_config.get('NAME', 'dayhosting'),
                    autocommit=True
                )
            except Exception as e:
                print(f"[Database] MySQL Connection failed ({e}), falling back to SQLite local database.")
                cls._use_sqlite = True
        return cls._pool

    @classmethod
    async def execute(cls, query, params=None):
        query = query.replace("%s", "?") if cls._use_sqlite else query
        await cls.get_pool()

        if cls._use_sqlite:
            async with aiosqlite.connect(cls._sqlite_db_path) as db:
                await db.execute(query, params or ())
                await db.commit()
                return []
        else:
            pool = await cls.get_pool()
            async with pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(query, params or ())
                    return await cur.fetchall()

    @classmethod
    async def fetch_all(cls, query, params=None):
        query = query.replace("%s", "?") if cls._use_sqlite else query
        await cls.get_pool()

        if cls._use_sqlite:
            async with aiosqlite.connect(cls._sqlite_db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute(query, params or ()) as cursor:
                    rows = await cursor.fetchall()
                    return [dict(r) for r in rows]
        else:
            pool = await cls.get_pool()
            async with pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cur:
                    await cur.execute(query, params or ())
                    return await cur.fetchall()

    @classmethod
    async def init_db(cls):
        print("[Database] Running schema migrations & table initializations...")
        for sql in CREATE_TABLES_SQL:
            try:
                await cls.execute(sql)
            except Exception as e:
                print(f"[Database Table Init Error]: {e}")
        print("[Database] All tables initialized successfully.")
