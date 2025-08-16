from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./mcq_app.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True)
    content = Column(Text)
    upload_date = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    test_sessions = relationship("TestSession", back_populates="document")

class TestSession(Base):
    __tablename__ = "test_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"))
    current_difficulty = Column(String, default="medium")
    total_questions = Column(Integer, default=0)
    correct_answers = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    current_batch = Column(Integer, default=1)
    question_batch=2 
    
    # Relationships
    document = relationship("Document", back_populates="test_sessions")
    questions = relationship("Question", back_populates="test_session")

class Question(Base):
    __tablename__ = "questions"
    
    id = Column(Integer, primary_key=True, index=True)
    test_session_id = Column(Integer, ForeignKey("test_sessions.id"))
    question_text = Column(Text)
    options = Column(Text)  # JSON string of options
    correct_answer = Column(String)
    user_answer = Column(String, nullable=True)
    is_correct = Column(Boolean, nullable=True)
    difficulty = Column(String)
    question_number = Column(Integer)
    
    # Relationship
    test_session = relationship("TestSession", back_populates="questions")

def create_tables():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
