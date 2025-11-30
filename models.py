import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

DATABASE_URL = os.environ.get("DATABASE_URL")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Player(Base):
    """Stores lifetime player data"""
    __tablename__ = "players"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    total_buyins = Column(Float, default=0.0)
    total_cashouts = Column(Float, default=0.0)
    total_profit_loss = Column(Float, default=0.0)
    sessions_played = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    transactions = relationship("Transaction", back_populates="player")
    session_results = relationship("SessionResult", back_populates="player")


class GameSession(Base):
    """Stores individual poker sessions"""
    __tablename__ = "game_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=True)
    total_pot = Column(Float, default=0.0)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)
    
    transactions = relationship("Transaction", back_populates="session")
    results = relationship("SessionResult", back_populates="session")


class Transaction(Base):
    """Stores all buy-ins and cash-outs"""
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False)
    session_id = Column(Integer, ForeignKey("game_sessions.id"), nullable=False)
    transaction_type = Column(String(20), nullable=False)
    amount = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    player = relationship("Player", back_populates="transactions")
    session = relationship("GameSession", back_populates="transactions")


class SessionResult(Base):
    """Stores final results for each player in each session"""
    __tablename__ = "session_results"
    
    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False)
    session_id = Column(Integer, ForeignKey("game_sessions.id"), nullable=False)
    total_invested = Column(Float, default=0.0)
    profit_loss = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    player = relationship("Player", back_populates="session_results")
    session = relationship("GameSession", back_populates="results")


def init_db():
    """Create all tables if they don't exist"""
    Base.metadata.create_all(bind=engine, checkfirst=True)


def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise
