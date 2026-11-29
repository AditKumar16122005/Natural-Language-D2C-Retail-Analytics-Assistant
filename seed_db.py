import random
import sqlite3
from datetime import datetime, timedelta

DB_PATH = "retail_analytics.db"


def seed_database(db_path: str = DB_PATH) -> None:
    random.seed(42)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS inventory;
        DROP TABLE IF EXISTS channels;
        DROP TABLE IF EXISTS products;

        CREATE TABLE products (
            sku_id TEXT PRIMARY KEY,
            sku_name TEXT NOT NULL,
            brand TEXT NOT NULL,
            category TEXT NOT NULL,
            mrp REAL NOT NULL,
            cogs REAL NOT NULL
        );

        CREATE TABLE channels (
            channel_id INTEGER PRIMARY KEY,
            channel_name TEXT NOT NULL,
            channel_type TEXT NOT NULL
        );

        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_date TEXT NOT NULL,
            sku_id TEXT NOT NULL,
            channel_id INTEGER NOT NULL,
            region TEXT NOT NULL,
            units_sold INTEGER NOT NULL,
            gross_revenue REAL NOT NULL,
            discount_amount REAL NOT NULL,
            net_revenue REAL NOT NULL,
            FOREIGN KEY (sku_id) REFERENCES products(sku_id),
            FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
        );

        CREATE TABLE inventory (
            inventory_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku_id TEXT NOT NULL,
            warehouse_city TEXT NOT NULL,
            stock_on_hand INTEGER NOT NULL,
            reorder_level INTEGER NOT NULL,
            FOREIGN KEY (sku_id) REFERENCES products(sku_id)
        );
        """
    )

    products = [
        ("SKU-101", "Vitamin C Face Wash 100ml", "Mamaearth", "Face Wash", 259.0, 78.0),
        ("SKU-102", "Onion Hair Fall Shampoo 250ml", "Mamaearth", "Hair Care", 349.0, 105.0),
        ("SKU-103", "Ubtan Face Scrub 100g", "Mamaearth", "Skincare", 349.0, 98.0),
        ("SKU-201", "1% Hyaluronic Sunscreen Aqua Gel 50g", "The Derma Co", "Sunscreen", 499.0, 140.0),
        ("SKU-202", "10% Niacinamide Face Serum 30ml", "The Derma Co", "Serum", 599.0, 155.0),
        ("SKU-203", "2% Salicylic Acid Face Wash 100ml", "The Derma Co", "Face Wash", 299.0, 85.0),
        ("SKU-301", "Glow+ Dewy Sunscreen SPF 50 50g", "Aqualogica", "Sunscreen", 449.0, 125.0),
        ("SKU-302", "Hydrate+ Gel Moisturizer 100g", "Aqualogica", "Moisturizer", 399.0, 112.0),
        ("SKU-401", "Ceramide & Vitamin C Sunscreen 50g", "Dr. Sheth's", "Sunscreen", 499.0, 138.0),
        ("SKU-402", "Kesar & Kojic Acid Serum 30ml", "Dr. Sheth's", "Serum", 649.0, 170.0),
        ("SKU-501", "Intense Moisture Hair Serum 50ml", "BBlunt", "Hair Care", 550.0, 150.0),
        ("SKU-502", "Hot Shot Heat Protection Mist 150ml", "BBlunt", "Hair Care", 450.0, 122.0),
    ]
    cur.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)", products)

    channels = [
        (1, "Brand D2C Website", "D2C"),
        (2, "Blinkit", "Quick Commerce"),
        (3, "Zepto", "Quick Commerce"),
        (4, "Amazon India", "Marketplace"),
        (5, "Nykaa", "Marketplace"),
        (6, "General Trade Retail", "Offline Retail"),
    ]
    cur.executemany("INSERT INTO channels VALUES (?, ?, ?)", channels)

    regions = ["North", "West", "South", "East"]
    channel_discount_rates = {
        1: (0.10, 0.20),  # D2C
        2: (0.05, 0.15),  # Blinkit
        3: (0.05, 0.15),  # Zepto
        4: (0.15, 0.30),  # Amazon
        5: (0.12, 0.25),  # Nykaa
        6: (0.00, 0.08),  # General Trade
    }

    base_date = datetime(2026, 9, 1)
    order_rows = []
    for _ in range(1500):
        sku_id, _, _, _, mrp, _ = random.choice(products)
        channel_id = random.choices([1, 2, 3, 4, 5, 6], weights=[22, 20, 16, 20, 12, 10])[0]
        region = random.choice(regions)
        order_date = (base_date + timedelta(days=random.randint(0, 89))).strftime("%Y-%m-%d")
        units = random.randint(1, 8) if channel_id != 6 else random.randint(10, 45)
        gross = round(mrp * units, 2)
        min_d, max_d = channel_discount_rates[channel_id]
        discount = round(gross * random.uniform(min_d, max_d), 2)
        net = round(gross - discount, 2)
        order_rows.append((order_date, sku_id, channel_id, region, units, gross, discount, net))

    cur.executemany(
        """
        INSERT INTO orders (
            order_date, sku_id, channel_id, region,
            units_sold, gross_revenue, discount_amount, net_revenue
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        order_rows,
    )

    warehouses = ["Delhi NCR", "Mumbai", "Bengaluru", "Kolkata"]
    inventory_rows = []
    for sku_id, _, _, _, _, _ in products:
        for city in warehouses:
            reorder_level = random.choice([150, 200, 250])
            # Intentionally create ~20% low-stock SKUs for realistic stockout alerts
            stock = (
                random.randint(25, reorder_level - 15)
                if random.random() < 0.22
                else random.randint(reorder_level + 20, 850)
            )
            inventory_rows.append((sku_id, city, stock, reorder_level))

    cur.executemany(
        """
        INSERT INTO inventory (sku_id, warehouse_city, stock_on_hand, reorder_level)
        VALUES (?, ?, ?, ?)
        """,
        inventory_rows,
    )

    conn.commit()
    conn.close()
    print(f"Seeded {db_path}: {len(products)} SKUs, {len(channels)} channels, {len(order_rows)} orders, {len(inventory_rows)} inventory records.")


if __name__ == "__main__":
    seed_database()