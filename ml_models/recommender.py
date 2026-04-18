import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import requests
import os
import random
from typing import Optional, List
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("SPOONACULAR_API_KEY")

# ── Load food data once at startup ──────────────────────────────────────────
_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "food_data.csv")
_df = None

def _get_df():
    global _df
    if _df is None:
        _df = pd.read_csv(_DATA_PATH)
        _df["features"] = (
            _df["tags"].fillna("") + " " +
            _df["mood"].fillna("") + " " +
            _df["time_of_day"].fillna("") + " " +
            _df["region"].fillna("") + " " +
            _df["diet"].fillna("")
        )
    return _df


# ── Explanation Templates ────────────────────────────────────────────────────
MOOD_MESSAGES = {
    "happy":     "You're in a great mood! We picked something celebratory for you 🎉",
    "sad":       "Feeling down? Let comfort food wrap you in a warm hug 🤗",
    "tired":     "Low on energy? Try something light and easy to digest 😴",
    "energetic": "Feeling pumped? Here's something bold and flavourful to match! ⚡",
}
TIME_MESSAGES = {
    "breakfast": "Starting the day right with a nourishing breakfast pick ☀️",
    "lunch":     "A satisfying midday meal to keep you going 🌤",
    "dinner":    "Wind down your day with this perfect dinner choice 🌙",
    "snack":     "Perfect for a quick bite between meals 🍟",
}
REGION_MESSAGES = {
    "north-indian": "A classic from North India's rich culinary tradition 🧅",
    "south-indian": "Authentic flavours from the coconut-spiced South 🥥",
    "street-food":  "India's streets are calling your name! 🛺",
    "coastal":      "Fresh from India's beautiful coastline 🐟",
    "mughlai":      "Royal Mughal feast — fit for a nawab 👑",
    "rajasthani":   "Desert kingdom flavours with bold spices 🏜",
    "gujarati":     "Light, sweet-spiced Gujarati goodness 🌼",
    "eastern":      "Subtle, aromatic flavours from East India 🌿",
}
CRAVING_MAP = {
    "spicy":  ["high", "very-high"],
    "mild":   ["low", "none"],
    "sweet":  "sweet",
    "light":  ["low"],
    "heavy":  ["high", "medium"],
    "fried":  "fried",
    "grilled":"grilled",
}


def _safe_int(val):
    try:
        return int(val)
    except (ValueError, TypeError):
        return 0


def _build_explanation(mood: str, time_of_day: str, region: str, craving: str, name: str) -> str:
    """Build a personalised explanation for a recommendation."""
    parts = []
    if mood and mood in MOOD_MESSAGES:
        parts.append(MOOD_MESSAGES[mood])
    elif time_of_day and time_of_day in TIME_MESSAGES:
        parts.append(TIME_MESSAGES[time_of_day])
    if region and region in REGION_MESSAGES:
        parts.append(REGION_MESSAGES[region])
    if craving:
        parts.append(f"Matched your '{craving}' craving perfectly.")
    if not parts:
        parts.append(f"{name} is a beloved classic worth trying today!")
    return " ".join(parts[:2])  # Keep concise


def _confidence_score(row, mood: str, time_of_day: str, region: str, diet: str, craving: str) -> int:
    """Return a confidence score 60–99 based on how many filters match."""
    score = 60
    if mood and mood.lower() in str(row.get("mood", "")).lower():       score += 10
    if time_of_day and time_of_day.lower() in str(row.get("time_of_day", "")).lower(): score += 10
    if region and region.lower() in str(row.get("region", "")).lower():  score += 10
    if diet and diet.lower() in str(row.get("diet", "")).lower():        score += 8
    if craving:
        tag_str = str(row.get("tags", "")).lower()
        spice = str(row.get("spice_level", "")).lower()
        c = craving.lower()
        if c in ("spicy", "heavy") and spice in ("high", "very-high"):  score += 7
        if c in ("mild", "light") and spice in ("low", "none"):          score += 7
        if c in tag_str:                                                   score += 5
    return min(score, 99)


def _rows_to_list(rows, mood="", time_of_day="", region="", diet="", craving=""):
    results = []
    for _, row in rows.iterrows():
        name = str(row["name"])
        results.append({
            "name":        name,
            "tags":        [t.strip() for t in str(row.get("tags", "")).split() if t.strip()],
            "mood":        str(row.get("mood", "") or ""),
            "region":      str(row.get("region", "") or ""),
            "diet":        str(row.get("diet", "veg") or "veg"),
            "spice_level": str(row.get("spice_level", "medium") or "medium"),
            "calories":    _safe_int(row.get("calories", 0)),
            "description": str(row.get("description", "") or ""),
            "explanation": _build_explanation(mood, time_of_day, region, craving, name),
            "confidence":  _confidence_score(row, mood, time_of_day, region, diet, craving),
            "image":       _get_food_image(name),
        })
    return results


# ── Image Map ────────────────────────────────────────────────────────────────
def _get_food_image(name: str) -> str:
    IMAGE_MAP = {
        "Paneer Tikka":          "https://images.unsplash.com/photo-1567188040759-fb8a883dc6d8?w=500&q=80",
        "Chicken Biryani":       "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=500&q=80",
        "Masala Dosa":           "https://images.unsplash.com/photo-1589301763000-4cf03f0d4d8a?w=500&q=80",
        "Samosa":                "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=500&q=80",
        "Chole Bhature":         "https://images.unsplash.com/photo-1626500155296-aaddc6085c3e?w=500&q=80",
        "Dal Makhani":           "https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=500&q=80",
        "Butter Chicken":        "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=500&q=80",
        "Idli Sambar":           "https://images.unsplash.com/photo-1630409346824-4f0e7b080087?w=500&q=80",
        "Pav Bhaji":             "https://images.unsplash.com/photo-1626500155296-aaddc6085c3e?w=500&q=80",
        "Fish Curry":            "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=500&q=80",
        "Aloo Paratha":          "https://images.unsplash.com/photo-1604152135912-04a022e23696?w=500&q=80",
        "Rajma Chawal":          "https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=500&q=80",
        "Hyderabadi Biryani":    "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=500&q=80",
        "Pani Puri":             "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=500&q=80",
        "Vada Pav":              "https://images.unsplash.com/photo-1613292443284-8d10ef9383fe?w=500&q=80",
        "Palak Paneer":          "https://images.unsplash.com/photo-1604152135912-04a022e23696?w=500&q=80",
        "Gulab Jamun":           "https://images.unsplash.com/photo-1593252719170-d36e7b2eb9f2?w=500&q=80",
        "Jalebi":                "https://images.unsplash.com/photo-1606471191009-63994c53433b?w=500&q=80",
        "Masala Chai":           "https://images.unsplash.com/photo-1556679343-c7306c1976bc?w=500&q=80",
        "Lassi":                 "https://images.unsplash.com/photo-1571091718767-18b5b1457add?w=500&q=80",
        "Tandoori Chicken":      "https://images.unsplash.com/photo-1567188040759-fb8a883dc6d8?w=500&q=80",
        "Dhokla":                "https://images.unsplash.com/photo-1630409346824-4f0e7b080087?w=500&q=80",
        "Chicken 65":            "https://images.unsplash.com/photo-1567188040759-fb8a883dc6d8?w=500&q=80",
        "Seekh Kebab":           "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=500&q=80",
        "Kulfi":                 "https://images.unsplash.com/photo-1593252719170-d36e7b2eb9f2?w=500&q=80",
        "Mutton Rogan Josh":     "https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=500&q=80",
        "Sarson Da Saag":        "https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=500&q=80",
        "Chettinad Chicken":     "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=500&q=80",
        "Prawn Masala":          "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=500&q=80",
    }
    if name in IMAGE_MAP:
        return IMAGE_MAP[name]
    fallbacks = [
        "https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=500&q=80",
        "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=500&q=80",
        "https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=500&q=80",
        "https://images.unsplash.com/photo-1567188040759-fb8a883dc6d8?w=500&q=80",
        "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=500&q=80",
        "https://images.unsplash.com/photo-1630409346824-4f0e7b080087?w=500&q=80",
    ]
    return fallbacks[abs(hash(name)) % len(fallbacks)]


# ── TF-IDF Similarity ────────────────────────────────────────────────────────
def _similar_from_csv(query_features: str, top_n: int = 6,
                       exclude_names: Optional[List[str]] = None):
    df = _get_df().copy()
    if exclude_names:
        df = df[~df["name"].isin(exclude_names)]
    vectorizer = TfidfVectorizer()
    all_features = list(df["features"]) + [query_features]
    tfidf_matrix = vectorizer.fit_transform(all_features)
    scores = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1]).flatten()
    df = df.copy()
    df["score"] = scores
    top = df.nlargest(top_n, "score")
    return _rows_to_list(top)


# ── Public API Functions ─────────────────────────────────────────────────────

def get_recommendations(food_name: str):
    """Classic name-based search — Spoonacular primary, CSV fallback."""
    if not API_KEY:
        return _similar_from_csv(food_name)
    try:
        search_url = (
            f"https://api.spoonacular.com/recipes/complexSearch"
            f"?query={food_name}&number=1&apiKey={API_KEY}"
        )
        search_response = requests.get(search_url, timeout=5).json()
        if "results" not in search_response or not search_response["results"]:
            return _similar_from_csv(food_name)

        food_id   = search_response["results"][0]["id"]
        similar_url = (
            f"https://api.spoonacular.com/recipes/{food_id}/similar"
            f"?number=6&apiKey={API_KEY}"
        )
        similar_data = requests.get(similar_url, timeout=5).json()
        results = []
        for item in similar_data:
            results.append({
                "name":        item["title"],
                "tags":        [f"⏱ {item['readyInMinutes']}m", f"🍽 {item['servings']} servings"],
                "diet":        "unknown",
                "spice_level": "medium",
                "calories":    0,
                "description": "",
                "explanation": f"{item['title']} is a great match for what you searched!",
                "confidence":  72,
                "image":       f"https://spoonacular.com/recipeImages/{item['id']}-312x231.jpg",
            })
        return results if results else _similar_from_csv(food_name)
    except Exception as e:
        print(f"⚠ Spoonacular error, using local CSV: {e}")
        return _similar_from_csv(food_name)


def get_smart_recommendations(mood: str = "", time_of_day: str = "",
                               region: str = "", diet: str = "",
                               craving: str = "") -> list:
    """Filter-based smart recommendation with explanations and confidence."""
    df = _get_df().copy()

    if mood:       df = df[df["mood"].str.contains(mood, case=False, na=False)]
    if time_of_day: df = df[df["time_of_day"].str.contains(time_of_day, case=False, na=False)]
    if region:     df = df[df["region"].str.contains(region, case=False, na=False)]
    if diet:       df = df[df["diet"].str.contains(diet, case=False, na=False)]

    # Craving filter — map to spice_level or tag keywords
    if craving and not df.empty:
        craving_l = craving.lower()
        if craving_l in ("spicy",):
            mask = df["spice_level"].isin(["high", "very-high"])
            if mask.any(): df = df[mask]
        elif craving_l in ("mild", "light"):
            mask = df["spice_level"].isin(["low", "none", "medium"])
            if mask.any(): df = df[mask]
        elif craving_l in ("sweet",):
            mask = df["tags"].str.contains("sweet", case=False, na=False)
            if mask.any(): df = df[mask]
        elif craving_l in ("heavy",):
            mask = df["calories"].astype(str).apply(
                lambda x: _safe_int(x) >= 400
            )
            if mask.any(): df = df[mask]

    if df.empty:
        df = _get_df().copy()  # Fallback to full dataset

    sampled = df.sample(min(6, len(df)))
    return _rows_to_list(sampled, mood=mood, time_of_day=time_of_day,
                         region=region, diet=diet, craving=craving)


def get_today_special() -> dict:
    """Return a random featured dish as Today's Special."""
    df = _get_df()
    row = df.sample(1).iloc[0]
    name = str(row["name"])
    return {
        "name":        name,
        "description": str(row.get("description", "") or ""),
        "region":      str(row.get("region", "") or ""),
        "diet":        str(row.get("diet", "veg") or "veg"),
        "spice_level": str(row.get("spice_level", "medium") or "medium"),
        "calories":    _safe_int(row.get("calories", 0)),
        "tags":        [t.strip() for t in str(row.get("tags", "")).split() if t.strip()],
        "explanation": _build_explanation("", "", str(row.get("region","") or ""), "", name),
        "confidence":  random.randint(85, 99),
        "image":       _get_food_image(name),
    }


def get_surprise_recommendation() -> dict:
    """Completely random dish — the 'Surprise Me' feature."""
    df = _get_df()
    row = df.sample(1).iloc[0]
    name = str(row["name"])
    mood = str(row.get("mood", "") or "")
    return {
        "name":        name,
        "description": str(row.get("description", "") or ""),
        "region":      str(row.get("region", "") or ""),
        "diet":        str(row.get("diet", "veg") or "veg"),
        "spice_level": str(row.get("spice_level", "medium") or "medium"),
        "calories":    _safe_int(row.get("calories", 0)),
        "tags":        [t.strip() for t in str(row.get("tags", "")).split() if t.strip()],
        "explanation": f"Surprise! Our AI picked {name} at random — step out of your comfort zone today! 🎲",
        "confidence":  random.randint(70, 95),
        "image":       _get_food_image(name),
    }


def search_foods(query: str) -> list:
    """Autocomplete search across food names."""
    df = _get_df()
    matches = df[df["name"].str.contains(query, case=False, na=False)]
    return matches["name"].head(8).tolist()