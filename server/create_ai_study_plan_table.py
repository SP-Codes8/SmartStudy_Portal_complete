from database import engine
from models import Base, AIStudyPlan

def create_ai_study_plan_table():
    print("Creating 'AIStudyPlan' table...")
    # This will create any tables in models.Base that don't exist yet
    Base.metadata.create_all(bind=engine)
    print("✅ Ensure 'AIStudyPlan' table exists.")

if __name__ == "__main__":
    try:
        create_ai_study_plan_table()
    except Exception as e:
        print(f"❌ Error: {e}")
