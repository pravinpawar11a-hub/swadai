from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import models
from database import SessionLocal, engine
from ml_models.recommender import (
    get_recommendations,
    get_smart_recommendations,
    get_today_special,
    get_surprise_recommendation,
    search_foods,
)

# Create all database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Swad AI — Indian Food Recommender", version="2.0.0")

# CORS — allow all origins (restrict in production as needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ── Pydantic Models ──────────────────────────────────────────────────────────

class LikedFood(BaseModel):
    name: str
    tags: list[str]


# ── DB Helper ────────────────────────────────────────────────────────────────

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Route: Serve Homepage ────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


# ── Route: Classic Recommendation (backward compatible) ──────────────────────

@app.get("/api/recommend/{food_name}")
def recommend_food(food_name: str):
    try:
        results = get_recommendations(food_name)
        # Save to history
        _save_history(f"search:{food_name}", results)
        return {"recommendations": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Route: Smart Recommendation (mood / time / region / diet) ────────────────

@app.get("/api/smart-recommend")
def smart_recommend(
    mood: Optional[str] = Query(None),
    time_of_day: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    diet: Optional[str] = Query(None),
    craving: Optional[str] = Query(None),
):
    try:
        results = get_smart_recommendations(
            mood=mood or "",
            time_of_day=time_of_day or "",
            region=region or "",
            diet=diet or "",
            craving=craving or "",
        )
        query_label = ",".join(filter(None, [mood, time_of_day, region, diet, craving])) or "smart"
        _save_history(f"smart:{query_label}", results)
        return {"recommendations": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Route: Today's Special ───────────────────────────────────────────────────

@app.get("/api/today-special")
def today_special():
    try:
        return get_today_special()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Route: Surprise Me ───────────────────────────────────────────────────────

@app.get("/api/surprise")
def surprise_me():
    try:
        result = get_surprise_recommendation()
        _save_history("surprise", [result])
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Route: Autocomplete Search ───────────────────────────────────────────────

@app.get("/api/search")
def search(q: str = Query(..., min_length=1)):
    try:
        results = search_foods(q)
        return {"suggestions": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Route: Like a Food Item ──────────────────────────────────────────────────

@app.post("/api/like")
def save_liked_food(food: LikedFood):
    db = SessionLocal()
    try:
        tags_string = " ".join(food.tags)
        new_like = models.LikedItem(name=food.name, tags=tags_string)
        db.add(new_like)
        db.commit()
        print(f"✅ Liked: {food.name} | Tags: {tags_string}")
        return {"status": "success", "message": f"❤️ AI noted that you love {food.name}!"}
    except Exception as e:
        print(f"🔥 DB Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to save like.")
    finally:
        db.close()


# ── Route: Recommendation History ────────────────────────────────────────────

@app.get("/api/history")
def get_history():
    db = SessionLocal()
    try:
        liked = db.query(models.LikedItem).order_by(models.LikedItem.id.desc()).limit(20).all()
        history = db.query(models.RecommendationHistory).order_by(
            models.RecommendationHistory.id.desc()
        ).limit(10).all()

        return {
            "liked": [
                {"name": item.name, "tags": item.tags.split(), "created_at": str(item.created_at)}
                for item in liked
            ],
            "searches": [
                {"query": h.query, "results": h.result_names.split(","), "created_at": str(h.created_at)}
                for h in history
            ],
        }
    finally:
        db.close()


# ── Internal Helper: Save Recommendation to History ──────────────────────────

def _save_history(query: str, results: list):
    db = SessionLocal()
    try:
        names = ",".join(r["name"] for r in results[:6])
        record = models.RecommendationHistory(query=query, result_names=names)
        db.add(record)
        db.commit()
    except Exception as e:
        print(f"⚠ History save failed: {e}")
    finally:
        db.close()