from database import engine, Base
import models  # IMPORTANT: ensures all models are registered

Base.metadata.create_all(bind=engine)
print("✅ Tables created successfully")
