import pandas as pd
from database import engine, Base, SessionLocal
from models import FoodItem

# 1. Database mein khali table create karo
Base.metadata.create_all(bind=engine)

def load_data():
    db = SessionLocal()
    
    # 2. Check karo ki table khali hai ya nahi
    if db.query(FoodItem).count() == 0:
        # 3. CSV read karo aur DB mein insert karo
        df = pd.read_csv('data/food_data.csv')
        for index, row in df.iterrows():
            food = FoodItem(name=row['name'], tags=row['tags'])
            db.add(food)
        db.commit()
        print("✅ Data successfully loaded from CSV to SQLite Database!")
    else:
        print("⚠️ Data pehle se database mein maujood hai.")
    
    db.close()

if __name__ == "__main__":
    load_data()