from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from database import Base


class FoodItem(Base):
    __tablename__ = "food_items"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    tags = Column(String)


class LikedItem(Base):
    __tablename__ = "liked_items"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    tags = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RecommendationHistory(Base):
    __tablename__ = "recommendation_history"
    id = Column(Integer, primary_key=True, index=True)
    query = Column(String)          # e.g. "Paneer Tikka" or "mood=happy,region=south-indian"
    result_names = Column(String)   # comma-separated list of recommended dish names
    created_at = Column(DateTime(timezone=True), server_default=func.now())