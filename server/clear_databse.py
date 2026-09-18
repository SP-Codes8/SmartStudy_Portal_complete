import sqlite3

DB_PATH = "smartstudy.db"   # change to your DB file

def clear_all_tables():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Get all table names (excluding sqlite internal tables)
    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table' AND name NOT LIKE 'sqlite_%';
    """)
    tables = cursor.fetchall()

    # Disable foreign key checks
    cursor.execute("PRAGMA foreign_keys = OFF;")

    for (table,) in tables:
        cursor.execute(f"DELETE FROM {table};")

    conn.commit()
    conn.close()

    print("✅ All table entries deleted successfully")

if __name__ == "__main__":
    clear_all_tables()
