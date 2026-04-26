"""Seed the database with sample categories, products, and an admin user."""

import sqlite3
import hashlib
import os

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "store.db")


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def seed():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")

    # Categories
    categories = [
        ("أعشاب طبية", "مجموعة متنوعة من الأعشاب الطبية الطبيعية", "🌿"),
        ("توابل وبهارات", "أجود أنواع التوابل والبهارات الطازجة", "🌶️"),
        ("زيوت طبيعية", "زيوت طبيعية نقية ومعصورة على البارد", "🫒"),
        ("عسل طبيعي", "عسل نحل طبيعي من أجود المناحل", "🍯"),
        ("مكسرات وتمور", "مكسرات محمصة وتمور فاخرة", "🥜"),
        ("عطور ومستحضرات", "عطور طبيعية ومستحضرات العناية", "🌸"),
    ]
    db.executemany(
        "INSERT OR IGNORE INTO categories (name, description, icon) VALUES (?, ?, ?)",
        categories,
    )

    # Get category IDs
    cats = {}
    for row in db.execute("SELECT id, name FROM categories"):
        cats[row[1]] = row[0]

    # Products
    products = [
        # أعشاب طبية
        ("بابونج مجفف", "بابونج طبيعي مجفف، مهدئ للأعصاب ومفيد للجهاز الهضمي. يساعد على الاسترخاء والنوم العميق.",
         45.0, 55.0, cats["أعشاب طبية"], "https://images.unsplash.com/photo-1587593810167-a84920ea0781?w=400", 150, "جرام", "100 جرام", 1),
        ("نعناع مجفف", "نعناع طازج مجفف بعناية، منعش ومفيد للمعدة وعسر الهضم.",
         35.0, None, cats["أعشاب طبية"], "https://images.unsplash.com/photo-1628556270448-4d4e4148e1b1?w=400", 200, "جرام", "100 جرام", 1),
        ("يانسون", "يانسون طبيعي عالي الجودة، مفيد للمغص وطارد للغازات.",
         30.0, 40.0, cats["أعشاب طبية"], "https://images.unsplash.com/photo-1615485290382-441e4d049cb5?w=400", 180, "جرام", "100 جرام", 0),
        ("كركديه", "كركديه سوداني فاخر، مشروب منعش يساعد في تنظيم ضغط الدم.",
         40.0, None, cats["أعشاب طبية"], "https://images.unsplash.com/photo-1544787219-7f47ccb76574?w=400", 120, "جرام", "200 جرام", 1),
        ("شاي أخضر", "شاي أخضر صيني فاخر، غني بمضادات الأكسدة.",
         60.0, 75.0, cats["أعشاب طبية"], "https://images.unsplash.com/photo-1556881286-fc6915169721?w=400", 100, "جرام", "200 جرام", 0),
        ("مرمية", "مرمية طبيعية مجففة، مفيدة للحلق والجهاز التنفسي.",
         38.0, None, cats["أعشاب طبية"], "https://images.unsplash.com/photo-1509316785289-025f5b846b35?w=400", 90, "جرام", "100 جرام", 0),

        # توابل وبهارات
        ("كركم مطحون", "كركم هندي نقي مطحون، مضاد للالتهابات وغني بالفوائد الصحية.",
         50.0, 65.0, cats["توابل وبهارات"], "https://images.unsplash.com/photo-1615485290382-441e4d049cb5?w=400", 100, "جرام", "200 جرام", 1),
        ("زنجبيل مطحون", "زنجبيل طازج مطحون، يقوي المناعة ومفيد لنزلات البرد.",
         45.0, None, cats["توابل وبهارات"], "https://images.unsplash.com/photo-1615485290382-441e4d049cb5?w=400", 130, "جرام", "200 جرام", 0),
        ("قرفة سيلانية", "قرفة سيلانية أصلية، عطرية ومفيدة لتنظيم السكر في الدم.",
         70.0, 85.0, cats["توابل وبهارات"], "https://images.unsplash.com/photo-1587132137056-bfbf0166836e?w=400", 80, "جرام", "100 جرام", 1),
        ("حبة البركة", "حبة البركة (الحبة السوداء) العلاج الشامل، تقوي المناعة.",
         55.0, None, cats["توابل وبهارات"], "https://images.unsplash.com/photo-1599909533601-09158202fbb0?w=400", 110, "جرام", "250 جرام", 1),
        ("فلفل أسود", "فلفل أسود مطحون طازج، يضيف نكهة مميزة للطعام.",
         35.0, None, cats["توابل وبهارات"], "https://images.unsplash.com/photo-1599909533601-09158202fbb0?w=400", 160, "جرام", "100 جرام", 0),
        ("كمون مطحون", "كمون مصري فاخر مطحون، أساسي في المطبخ العربي.",
         25.0, 30.0, cats["توابل وبهارات"], "https://images.unsplash.com/photo-1599909533601-09158202fbb0?w=400", 200, "جرام", "200 جرام", 0),

        # زيوت طبيعية
        ("زيت زيتون بكر", "زيت زيتون بكر ممتاز معصور على البارد، من أجود أنواع الزيتون.",
         120.0, 150.0, cats["زيوت طبيعية"], "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?w=400", 50, "مل", "500 مل", 1),
        ("زيت حبة البركة", "زيت حبة البركة النقي المعصور على البارد، مقوي عام للجسم.",
         90.0, None, cats["زيوت طبيعية"], "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?w=400", 60, "مل", "250 مل", 1),
        ("زيت جوز الهند", "زيت جوز الهند العضوي، مفيد للبشرة والشعر والطبخ.",
         85.0, 100.0, cats["زيوت طبيعية"], "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?w=400", 70, "مل", "500 مل", 0),
        ("زيت السمسم", "زيت سمسم طبيعي معصور على البارد، غني بالمعادن.",
         75.0, None, cats["زيوت طبيعية"], "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?w=400", 45, "مل", "250 مل", 0),

        # عسل طبيعي
        ("عسل جبلي", "عسل نحل جبلي طبيعي 100%، غني بالفيتامينات والمعادن.",
         180.0, 220.0, cats["عسل طبيعي"], "https://images.unsplash.com/photo-1587049352846-4a222e784d38?w=400", 40, "جرام", "500 جرام", 1),
        ("عسل سدر", "عسل سدر يمني أصلي، من أفخر أنواع العسل الطبيعي.",
         250.0, 300.0, cats["عسل طبيعي"], "https://images.unsplash.com/photo-1587049352846-4a222e784d38?w=400", 25, "جرام", "500 جرام", 1),
        ("عسل زهور برية", "عسل زهور برية متعدد المصادر، طعم مميز وفوائد عديدة.",
         150.0, None, cats["عسل طبيعي"], "https://images.unsplash.com/photo-1587049352846-4a222e784d38?w=400", 55, "جرام", "1 كيلو", 0),

        # مكسرات وتمور
        ("لوز محمص", "لوز محمص بدون ملح، وجبة صحية غنية بالبروتين.",
         95.0, 110.0, cats["مكسرات وتمور"], "https://images.unsplash.com/photo-1508061253366-f7da158b6d46?w=400", 80, "جرام", "250 جرام", 0),
        ("كاجو محمص", "كاجو محمص طازج، غني بالمعادن والفيتامينات.",
         110.0, None, cats["مكسرات وتمور"], "https://images.unsplash.com/photo-1508061253366-f7da158b6d46?w=400", 65, "جرام", "250 جرام", 1),
        ("تمر عجوة", "تمر عجوة المدينة الفاخر، من أجود أنواع التمور.",
         130.0, 160.0, cats["مكسرات وتمور"], "https://images.unsplash.com/photo-1508061253366-f7da158b6d46?w=400", 45, "جرام", "500 جرام", 1),
        ("فستق حلبي", "فستق حلبي فاخر محمص، نكهة مميزة وقيمة غذائية عالية.",
         140.0, None, cats["مكسرات وتمور"], "https://images.unsplash.com/photo-1508061253366-f7da158b6d46?w=400", 35, "جرام", "250 جرام", 0),

        # عطور ومستحضرات
        ("ماء ورد طبيعي", "ماء ورد طبيعي نقي، للبشرة والطبخ والمشروبات.",
         45.0, 55.0, cats["عطور ومستحضرات"], "https://images.unsplash.com/photo-1527799820374-dcf8d9d4a388?w=400", 90, "مل", "250 مل", 0),
        ("زيت أرجان", "زيت أرجان مغربي أصلي، سر جمال البشرة والشعر.",
         120.0, 150.0, cats["عطور ومستحضرات"], "https://images.unsplash.com/photo-1527799820374-dcf8d9d4a388?w=400", 40, "مل", "100 مل", 1),
        ("صابون غار حلبي", "صابون غار حلبي طبيعي 100%، مرطب ومغذي للبشرة.",
         65.0, None, cats["عطور ومستحضرات"], "https://images.unsplash.com/photo-1527799820374-dcf8d9d4a388?w=400", 60, "قطعة", "قطعة واحدة", 0),
    ]

    existing = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if existing == 0:
        db.executemany(
            """INSERT INTO products (name, description, price, old_price, category_id,
               image_url, stock, unit, weight, is_featured)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            products,
        )

    # Admin user (password: admin123)
    admin_exists = db.execute(
        "SELECT id FROM users WHERE email = 'admin@herbal-store.com'"
    ).fetchone()
    if not admin_exists:
        db.execute(
            """INSERT INTO users (name, email, phone, password_hash, is_admin)
               VALUES (?, ?, ?, ?, 1)""",
            ("مدير المتجر", "admin@herbal-store.com", "01000000000", hash_password("admin123")),
        )

    # Sample customer (password: 1234)
    customer_exists = db.execute(
        "SELECT id FROM users WHERE email = 'ahmed@example.com'"
    ).fetchone()
    if not customer_exists:
        db.execute(
            """INSERT INTO users (name, email, phone, password_hash, address, city)
               VALUES (?, ?, ?, ?, ?, ?)""",
            ("أحمد محمد", "ahmed@example.com", "01111111111", hash_password("1234"),
             "شارع التحرير", "القاهرة"),
        )

    db.commit()
    db.close()
    print("Database seeded successfully!")


if __name__ == "__main__":
    seed()
