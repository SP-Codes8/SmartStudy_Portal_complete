import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Hardcoded from database.py just to be sure
DATABASE_URL = "mysql+pymysql://root:root@127.0.0.1:3306/smartstudy?charset=utf8"

print(f"Connecting to database: {DATABASE_URL}")

try:
    engine = create_engine(DATABASE_URL)
    with engine.connect() as connection:
        print("Checking schema for AIStudyPlan table...")
        result = connection.execute(text("DESCRIBE AIStudyPlan;"))
        
        with open("schema_output.txt", "w") as f:
            # Check Version
            version = connection.execute(text("SELECT VERSION()")).scalar()
            f.write(f"MySQL Version: {version}\n\n")

            # Check Table Collation
            f.write(f"{'Field':<20} {'Type':<20} {'Collation':<20} {'Null':<10} {'Key':<10}\n")
            f.write("-" * 80 + "\n")
            
            result = connection.execute(text("SHOW FULL COLUMNS FROM AIStudyPlan;"))
            
            found = False
            for row in result:
                # Field, Type, Collation, Null, Key, Default, Extra, Privileges, Comment
                field = row[0]
                type_ = row[1]
                collation = row[2]
                null = row[3]
                key = row[4]
                
                line = f"{field:<20} {type_:<20} {str(collation):<20} {null:<10} {key:<10}\n"
                f.write(line)
                print(line.strip())
                
                if field == 'plan_content':
                    found = True
            
            if not found:
                msg = "\n❌ 'plan_content' column NOT FOUND in AIStudyPlan table!"
                f.write(msg)
                print(msg)

except Exception as e:
    print(f"❌ Error checking database: {e}")
