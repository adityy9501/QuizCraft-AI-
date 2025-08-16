from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class DocumentUpload(BaseModel):
    filename: str
    content: str

class MCQOption(BaseModel):
    A: str
    B: str
    C: str
    D: str

class MCQQuestion(BaseModel):
    question: str
    options: MCQOption
    correct_answer: str
    difficulty: str

class QuestionResponse(BaseModel):
    question_id: int
    user_answer: str

class TestResult(BaseModel):
    session_id: int
    score: int
    total_questions: int
    percentage: float
    difficulty: str
    performance_level: str

class ContinueTestRequest(BaseModel):
    session_id: int
    continue_test: bool

class TestSessionResponse(BaseModel):
    session_id: int
    questions: List[MCQQuestion]
    current_difficulty: str
    question_batch: int
