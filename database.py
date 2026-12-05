import os
import aiosqlite
import time

DB_NAME = "/app/data/market.db"

async def init_db():
    os.makedirs(os.path.dirname(DB_NAME), exist_ok=True)
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, is_vip INTEGER DEFAULT 0, vip_until INTEGER DEFAULT 0, is_banned INTEGER DEFAULT 0, deals_count INTEGER DEFAULT 0, rating REAL DEFAULT 5.0, invited_by INTEGER DEFAULT 0, referrals_count INTEGER DEFAULT 0)")
        await db.execute("CREATE TABLE IF NOT EXISTS ads (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, category TEXT, title TEXT, description TEXT, price TEXT, is_active INTEGER DEFAULT 1, boosted_at INTEGER DEFAULT 0)")
        await db.execute("CREATE TABLE IF NOT EXISTS deals (id INTEGER PRIMARY KEY AUTOINCREMENT, ad_id INTEGER, buyer_id INTEGER, seller_id INTEGER, status TEXT DEFAULT 'active')")
        await db.commit()



async def add_user(user_id: int, username: str, referrer_id: int = 0):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,)) as cursor:
            exists = await cursor.fetchone()
        if exists:
            return False, 0, False

        valid_ref = referrer_id if (referrer_id and referrer_id != user_id) else 0
        await db.execute("INSERT INTO users (user_id, username, invited_by) VALUES (?, ?, ?)", (user_id, username, valid_ref))
        
        reward_given = False
        new_ref_count = 0
        if valid_ref:
            async with db.execute("SELECT referrals_count FROM users WHERE user_id = ?", (valid_ref,)) as cursor:
                ref_user = await cursor.fetchone()
            if ref_user:
                new_ref_count = (ref_user["referrals_count"] or 0) + 1
                await db.execute("UPDATE users SET referrals_count = ? WHERE user_id = ?", (new_ref_count, valid_ref))
                if new_ref_count % 5 == 0:
                    reward_given = True
        await db.commit()
        return True, new_ref_count, reward_given


async def get_user(user_id: int):
    now = int(time.time())
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
            user = await cursor.fetchone()
            
        # Проверяем, не истёк ли VIP-статус
        if user and user["is_vip"] == 1 and user["vip_until"] > 0 and user["vip_until"] < now:
            await db.execute("UPDATE users SET is_vip = 0, vip_until = 0 WHERE user_id = ?", (user_id,))
            await db.commit()
            async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
                user = await cursor.fetchone()
                
        return user

async def set_vip(user_id: int, days: int = 30):
    now = int(time.time())
    duration = days * 86400  # 86400 секунд в сутках
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT is_vip, vip_until FROM users WHERE user_id = ?", (user_id,)) as cursor:
            user = await cursor.fetchone()
            
        if days <= 0:
            await db.execute("UPDATE users SET is_vip = 0, vip_until = 0 WHERE user_id = ?", (user_id,))
        else:
            # Если VIP уже активен, продлеваем от текущей даты окончания
            base_time = user["vip_until"] if (user and user["is_vip"] == 1 and user["vip_until"] > now) else now
            new_until = base_time + duration
            await db.execute("UPDATE users SET is_vip = 1, vip_until = ? WHERE user_id = ?", (new_until, user_id))
        await db.commit()

async def set_ban(user_id: int, status: int = 1):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE users SET is_banned = ? WHERE user_id = ?", (status, user_id))
        await db.commit()

async def count_user_ads(user_id: int) -> int:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT COUNT(*) FROM ads WHERE user_id = ? AND is_active = 1", (user_id,)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0

async def add_ad(user_id: int, category: str, title: str, description: str, price: str):
    now = int(time.time())
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO ads (user_id, category, title, description, price, boosted_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, category, title, description, price, now)
        )
        await db.commit()

async def get_ad_by_id(ad_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        query = """
            SELECT ads.*, users.username, users.is_vip, users.deals_count, users.rating
            FROM ads
            JOIN users ON ads.user_id = users.user_id
            WHERE ads.id = ?
        """
        async with db.execute(query, (ad_id,)) as cursor:
            return await cursor.fetchone()

async def get_user_ads(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM ads WHERE user_id = ? AND is_active = 1 ORDER BY id DESC", (user_id,)) as cursor:
            return await cursor.fetchall()

async def delete_ad(ad_id: int, user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE ads SET is_active = 0 WHERE id = ? AND user_id = ?", (ad_id, user_id))
        await db.commit()

async def boost_ad(ad_id: int):
    now = int(time.time())
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE ads SET boosted_at = ? WHERE id = ?", (now, ad_id))
        await db.commit()

async def get_ads_by_category(category: str):
    now = int(time.time())
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        # Автоматически сбрасываем просроченные VIP перед выдачей каталога
        await db.execute("UPDATE users SET is_vip = 0, vip_until = 0 WHERE is_vip = 1 AND vip_until > 0 AND vip_until < ?", (now,))
        await db.commit()
        
        query = """
            SELECT ads.*, users.username, users.is_vip, users.deals_count, users.rating
            FROM ads 
            JOIN users ON ads.user_id = users.user_id 
            WHERE ads.category = ? AND ads.is_active = 1 AND users.is_banned = 0
            ORDER BY users.is_vip DESC, ads.boosted_at DESC, ads.id DESC
        """
        async with db.execute(query, (category,)) as cursor:
            return await cursor.fetchall()

# --- ФУНКЦИИ ДЛЯ ЧАТОВ И СДЕЛОК ---

async def get_active_deal(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        query = """
            SELECT deals.*, ads.title as ad_title, ads.price as ad_price
            FROM deals
            JOIN ads ON deals.ad_id = ads.id
            WHERE (deals.buyer_id = ? OR deals.seller_id = ?) AND deals.status = 'active'
            LIMIT 1
        """
        async with db.execute(query, (user_id, user_id)) as cursor:
            return await cursor.fetchone()

async def create_deal(ad_id: int, buyer_id: int, seller_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "INSERT INTO deals (ad_id, buyer_id, seller_id, status) VALUES (?, ?, ?, 'active')",
            (ad_id, buyer_id, seller_id)
        )
        await db.commit()
        return cursor.lastrowid

async def close_deal(deal_id: int, status: str = 'closed'):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE deals SET status = ? WHERE id = ?", (status, deal_id))
        await db.commit()

async def complete_deal_with_rating(deal_id: int, seller_id: int, stars: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("UPDATE deals SET status = 'completed' WHERE id = ?", (deal_id,))
        
        async with db.execute("SELECT deals_count, rating FROM users WHERE user_id = ?", (seller_id,)) as cursor:
            user = await cursor.fetchone()
            
        if user:
            old_count = user["deals_count"]
            old_rating = user["rating"]
            new_count = old_count + 1
            new_rating = round(((old_rating * old_count) + stars) / new_count, 2) if old_count > 0 else float(stars)
            await db.execute(
                "UPDATE users SET deals_count = ?, rating = ? WHERE user_id = ?",
                (new_count, new_rating, seller_id)
            )
        await db.commit()
# --- ФУНКЦИИ ДЛЯ АДМИН-ПАНЕЛИ ---

async def get_stats():
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as c:
            users_count = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM users WHERE is_vip = 1") as c:
            vip_count = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM ads WHERE is_active = 1") as c:
            ads_count = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM deals WHERE status = 'completed'") as c:
            deals_count = (await c.fetchone())[0]
        return users_count, vip_count, ads_count, deals_count

async def get_all_user_ids():
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT user_id FROM users WHERE is_banned = 0") as c:
            rows = await c.fetchall()
            return [row[0] for row in rows]
