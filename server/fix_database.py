"""
Script to update the database schema.
Run this once to add missing columns to existing tables.
"""
import sqlite3
import os

DB_PATH = "smartstudy.db"

def fix_database():
    if not os.path.exists(DB_PATH):
        print("Database file not found. It will be created automatically when you start the server.")
        return
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Fix 1: Add email column to Students table
        cursor.execute("PRAGMA table_info(Students)")
        student_columns = [column[1] for column in cursor.fetchall()]
        
        if "email" not in student_columns:
            print("Adding email column to Students table...")
            cursor.execute("ALTER TABLE Students ADD COLUMN email VARCHAR")
            conn.commit()
            print("✅ Email column added to Students table!")
        else:
            print("✅ Email column already exists in Students table.")
        
        # Fix 2: Add original_plan_id column to GeneratedStudyPlan table
        cursor.execute("PRAGMA table_info(GeneratedStudyPlan)")
        plan_columns = [column[1] for column in cursor.fetchall()]
        
        if "original_plan_id" not in plan_columns:
            print("Adding original_plan_id column to GeneratedStudyPlan table...")
            cursor.execute("ALTER TABLE GeneratedStudyPlan ADD COLUMN original_plan_id INTEGER")
            conn.commit()
            print("✅ original_plan_id column added to GeneratedStudyPlan table!")
        else:
            print("✅ original_plan_id column already exists in GeneratedStudyPlan table.")
        
        # Fix 3: Create new tables if they don't exist (Quiz, QuizAttempt, StudyStreak)
        # These will be created automatically by SQLAlchemy, but we check anyway
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='Quiz'")
        if not cursor.fetchone():
            print("Note: Quiz table will be created automatically on next server start.")
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='QuizAttempt'")
        if not cursor.fetchone():
            print("Note: QuizAttempt table will be created automatically on next server start.")
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='StudyStreak'")
        if not cursor.fetchone():
            print("Note: StudyStreak table will be created automatically on next server start.")
        
        conn.close()
        print("\n✅ Database updated successfully!")
        print("💡 Note: New tables (Quiz, QuizAttempt, StudyStreak) will be created automatically when you start the server.")
        
    except Exception as e:
        print(f"❌ Error updating database: {e}")
        print("\nAlternative: Delete smartstudy.db and restart the server to recreate it.")

if __name__ == "__main__":
    fix_database()

