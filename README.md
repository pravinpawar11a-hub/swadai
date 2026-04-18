# 🍛 SwadAI — Personalised Indian Food Recommender

> An AI-powered food recommendation web app with a rich Indian theme. Recommends authentic Indian dishes based on your **mood**, **time of day**, **region**, and **dietary preferences**.

![SwadAI](https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=1200&q=80)

---

## ✨ Features

| Feature | Description |
|---|---|
| 🧠 Smart Recommendations | Filter by mood, time, region & diet preference |
| 🔍 Search + Autocomplete | Instant dish search with live suggestions |
| ✨ Today's Special | AI-curated featured dish on every page load |
| ❤️ Like & Learn | Like dishes — AI learns your taste profile |
| 📜 History | View your liked dishes and past searches |
| 🌙 Dark Mode | Toggleable dark mode, persisted across sessions |
| 📱 Mobile-First | Fully responsive on all screen sizes |
| 🚀 Render Ready | One-click deployment to Render.com |

---

## 🗂 Project Structure

```
personalised-food-recommendation/
├── main.py                  # FastAPI app + all API routes
├── models.py                # SQLAlchemy DB models
├── database.py              # DB engine setup (SQLite/PostgreSQL)
├── requirements.txt         # Python dependencies (pinned)
├── render.yaml              # Render deployment config
├── .env                     # Your secret API keys (not committed)
├── .env.example             # Template for .env
├── .gitignore
│
├── ml_models/
│   └── recommender.py       # TF-IDF + Spoonacular recommendation logic
│
├── data/
│   └── food_data.csv        # 55+ Indian dishes with rich metadata
│
├── static/
│   ├── style.css            # Indian-themed CSS (saffron, green, dark mode)
│   └── app.js               # Frontend logic (filters, autocomplete, toasts)
│
└── templates/
    └── index.html           # Main HTML page (Jinja2 template)
```

---

## 🚀 Local Setup

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/swadai.git
cd swadai
```

### 2. Create virtual environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up environment variables
```bash
# Windows
copy .env.example .env

# Mac/Linux
cp .env.example .env
```
Open `.env` and add your Spoonacular API key:
```
SPOONACULAR_API_KEY=your_key_here
```
> 🔑 Get a free API key at [spoonacular.com/food-api](https://spoonacular.com/food-api)

### 5. Run the development server
```bash
uvicorn main:app --reload
```

Open your browser at **http://localhost:8000** 🎉

---

## 🌐 Deploy to Render

### Step-by-step Guide

1. **Push your code to GitHub**
   ```bash
   git init
   git add .
   git commit -m "feat: initial production-ready SwadAI app"
   git remote add origin https://github.com/YOUR_USERNAME/swadai.git
   git push -u origin main
   ```

2. **Create a Render account** at [render.com](https://render.com)

3. **Create a new Web Service**
   - Click **New → Web Service**
   - Connect your GitHub repository
   - Render will auto-detect `render.yaml`

4. **Configure Environment Variables** in Render Dashboard:
   - `SPOONACULAR_API_KEY` → your Spoonacular API key

5. **Deploy!** — Render will run:
   - **Build**: `pip install -r requirements.txt`
   - **Start**: `uvicorn main:app --host 0.0.0.0 --port $PORT`

> ⚠️ The free tier on Render spins down after 15 minutes of inactivity. First request after that may take ~30 seconds.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Home page |
| `GET` | `/api/recommend/{food_name}` | Classic name-based recommendations |
| `GET` | `/api/smart-recommend` | Filter-based smart recommendations |
| `GET` | `/api/today-special` | Random AI-curated featured dish |
| `GET` | `/api/search?q=paneer` | Autocomplete search |
| `GET` | `/api/history` | Liked dishes + search history |
| `POST` | `/api/like` | Save a liked dish |

---

## 🛠 Tech Stack

- **Backend**: FastAPI + Python 3.11
- **Database**: SQLite (local) / PostgreSQL (production)
- **ML**: scikit-learn TF-IDF + cosine similarity
- **External API**: Spoonacular Food API
- **Frontend**: Vanilla HTML + CSS + JavaScript
- **Fonts**: Google Fonts (Poppins + Mukta)
- **Deployment**: Render.com

---

## 📄 License

MIT License — use freely, attribution appreciated.

---

Made with ❤️ and 🌶 for Indian food lovers.
