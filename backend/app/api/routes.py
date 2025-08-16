from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import json
import os

from ..models.database import get_db, Document, TestSession, Question
from ..schemas.mcq_schemas import *
from ..services.document_processor import DocumentProcessor
from ..services.vector_store import VectorStore
from ..services.mcq_generator import MCQGenerator
from ..graph.mcq_graph import MCQTestGraph, MCQTestState

router = APIRouter()

doc_processor = DocumentProcessor()
vector_store = VectorStore()
mcq_generator = MCQGenerator()

@router.post("/upload-document/")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload and process document"""
    
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    
    content = await file.read()
    
    
    filename = file.filename.lower()
    try:
        if filename.endswith('.pdf'):
            text = doc_processor.extract_text_from_pdf(content)
        elif filename.endswith('.docx'):
            text = doc_processor.extract_text_from_docx(content)
        elif filename.endswith('.txt'):
            text = doc_processor.extract_text_from_txt(content)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type")
        
        # Save document to database
        db_document = Document(filename=file.filename, content=text)
        db.add(db_document)
        db.commit()
        db.refresh(db_document)
        
        
        chunks = doc_processor.chunk_text(text)
        vector_store.add_documents(db_document.id, chunks)
        
        return {
            "document_id": db_document.id,
            "filename": file.filename,
            "message": "Document uploaded and processed successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")

@router.post("/start-test/")
async def start_test(document_id: int, db: Session = Depends(get_db)):
    """Start a new test session"""
    
    
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    
    test_session = TestSession(
        document_id=document_id,
        current_difficulty="medium"
    )
    db.add(test_session)
    db.commit()
    db.refresh(test_session)
    
    
    initial_state = MCQTestState(
        document_id=document_id,
        session_id=test_session.id,
        difficulty="medium",
        questions_generated=[],
        current_question_batch=1,
        user_answers=[],
        score=0,
        total_questions=0,
        context_chunks=[],
        existing_questions=[],
        continue_test=True,
        test_complete=False
    )
    
    # Create graph instance
    graph = MCQTestGraph(vector_store, mcq_generator, db)
    
    # Run graph to generate first set of questions
    result_state = graph.run_test_cycle(initial_state)
    
    # Save questions to database
    for i, q_data in enumerate(result_state["questions_generated"]):
        question = Question(
            test_session_id=test_session.id,
            question_text=q_data["question"],
            options=json.dumps(q_data["options"]),
            correct_answer=q_data["correct_answer"],
            difficulty=q_data["difficulty"],
            question_number=i + 1
        )
        db.add(question)
    
    db.commit()
    
    # Format response
    mcq_questions = []
    for q_data in result_state["questions_generated"]:
        mcq_question = MCQQuestion(
            question=q_data["question"],
            options=MCQOption(**q_data["options"]),
            correct_answer=q_data["correct_answer"],
            difficulty=q_data["difficulty"]
        )
        mcq_questions.append(mcq_question)
    
    return TestSessionResponse(
        session_id=test_session.id,
        questions=mcq_questions,
        current_difficulty="medium",
        question_batch=1
    )

@router.post("/submit-answers/")
async def submit_answers(session_id: int, answers: List[QuestionResponse], db: Session = Depends(get_db)):
    """Submit answers for evaluation"""
    
    # Get test session
    test_session = db.query(TestSession).filter(TestSession.id == session_id).first()
    if not test_session:
        raise HTTPException(status_code=404, detail="Test session not found")
    
    # Update questions with user answers
    correct_count = 0
    for answer in answers:
        question = db.query(Question).filter(
            Question.test_session_id == session_id,
            Question.question_number == answer.question_id + 1  # Adjust for 0-based indexing
        ).first()
        
        if question:
            question.user_answer = answer.user_answer
            question.is_correct = (answer.user_answer == question.correct_answer)
            if question.is_correct:
                correct_count += 1
    
    # Update test session
    test_session.total_questions += len(answers)
    test_session.correct_answers += correct_count
    
    db.commit()
    
    # Calculate performance
    total_q = test_session.total_questions
    correct_a = test_session.correct_answers
    percentage = (correct_a / total_q) * 100 if total_q > 0 else 0
    
    # Determine performance level
    if percentage >= 80:
        performance_level = "Excellent"
    elif percentage >= 60:
        performance_level = "Good"
    else:
        performance_level = "Needs Improvement"
    
    return TestResult(
        session_id=session_id,
        score=correct_a,
        total_questions=total_q,
        percentage=percentage,
        difficulty=test_session.current_difficulty,
        performance_level=performance_level
    )

# @router.post("/continue-test/")
# async def continue_test(request: ContinueTestRequest, db: Session = Depends(get_db)):
#     """Continue test with next batch of questions"""
    
#     test_session = db.query(TestSession).filter(TestSession.id == request.session_id).first()
#     if not test_session:
#         raise HTTPException(status_code=404, detail="Test session not found")
    
#     if not request.continue_test:
#         # User chose to end the test
#         test_session.is_active = False
#         test_session.completed_at = datetime.utcnow()
#         db.commit()
        
#         return {"message": "Test completed successfully"}
    
#     # Adjust difficulty based on performance
#     current_percentage = (test_session.correct_answers / test_session.total_questions * 100) if test_session.total_questions > 0 else 0
#     new_difficulty = mcq_generator.adjust_difficulty(
#         test_session.correct_answers,
#         test_session.total_questions,
#         test_session.current_difficulty
#     )
    
#     test_session.current_difficulty = new_difficulty
#     db.commit()
    
#     # Get existing questions to avoid repetition
#     existing_questions = db.query(Question).filter(
#         Question.test_session_id == request.session_id
#     ).all()
#     existing_q_texts = [q.question_text for q in existing_questions]
    
#     # Generate new questions
#     initial_state = MCQTestState(
#         document_id=test_session.document_id,
#         session_id=request.session_id,
#         difficulty=new_difficulty,
#         questions_generated=[],
#         current_question_batch=len(existing_questions) // 10 + 1,
#         user_answers=[],
#         score=0,
#         total_questions=0,
#         context_chunks=[],
#         existing_questions=existing_q_texts,
#         continue_test=True,
#         test_complete=False
#     )
    
#     # Create graph and generate questions
#     graph = MCQTestGraph(vector_store, mcq_generator, db)
#     result_state = graph.run_test_cycle(initial_state)
    
#     # Save new questions to database
#     current_q_count = len(existing_questions)
#     for i, q_data in enumerate(result_state["questions_generated"]):
#         question = Question(
#             test_session_id=request.session_id,
#             question_text=q_data["question"],
#             options=json.dumps(q_data["options"]),
#             correct_answer=q_data["correct_answer"],
#             difficulty=q_data["difficulty"],
#             question_number=current_q_count + i + 1
#         )
#         db.add(question)
    
#     db.commit()
    
#     # Format response
#     mcq_questions = []
#     for q_data in result_state["questions_generated"]:
#         mcq_question = MCQQuestion(
#             question=q_data["question"],
#             options=MCQOption(**q_data["options"]),
#             correct_answer=q_data["correct_answer"],
#             difficulty=q_data["difficulty"]
#         )
#         mcq_questions.append(mcq_question)
    
#     return TestSessionResponse(
#         session_id=request.session_id,
#         questions=mcq_questions,
#         current_difficulty=new_difficulty,
#         question_batch=initial_state["current_question_batch"]
#     )


@router.post("/continue-test/")
async def continue_test(request: ContinueTestRequest, db: Session = Depends(get_db)):
    """Continue test with adjusted difficulty"""
    
    # Get test session
    test_session = db.query(TestSession).filter(TestSession.id == request.session_id).first()
    if not test_session:
        raise HTTPException(status_code=404, detail="Test session not found")
    
    if not request.continue_test:
        # User chose to end the test
        test_session.is_active = False
        test_session.completed_at = datetime.utcnow()
        db.commit()
        return {"message": "Test completed successfully"}
    
    try:
        # Get current performance
        current_score = test_session.correct_answers
        total_questions = test_session.total_questions
        current_difficulty = test_session.current_difficulty
        
        print(f"=== DIFFICULTY ADJUSTMENT DEBUG ===")
        print(f"Current Performance: {current_score}/{total_questions}")
        print(f"Current Difficulty: {current_difficulty}")
        
        # Calculate new difficulty BEFORE creating state
        new_difficulty = mcq_generator.adjust_difficulty(
            current_score,
            total_questions,
            current_difficulty
        )
        
        print(f"New Difficulty Calculated: {new_difficulty}")
        
        # CRITICAL: Update database with new difficulty IMMEDIATELY
        test_session.current_difficulty = new_difficulty
        db.commit()
        db.refresh(test_session)
        
        print(f"Difficulty saved to DB: {test_session.current_difficulty}")
        
        # Get existing questions to avoid repetition
        existing_questions = db.query(Question).filter(
            Question.test_session_id == request.session_id
        ).all()
        existing_q_texts = [q.question_text for q in existing_questions]
        
        # Create initial state with NEW difficulty
        initial_state = MCQTestState(
            document_id=test_session.document_id,
            session_id=test_session.id,
            difficulty=new_difficulty,  # ← THIS IS THE KEY CHANGE
            current_difficulty=new_difficulty,
            questions_generated=[],
            existing_questions=existing_q_texts,
            continue_test=True,
            test_complete=False
        )
        
        print(f"Initial state difficulty: {initial_state['difficulty']}")
        
        # Generate new questions with adjusted difficulty
        graph = MCQTestGraph(vector_store, mcq_generator, db)
        result_state = graph.run_test_cycle(initial_state)
        
        print(f"Generated questions difficulty check:")
        for i, q in enumerate(result_state["questions_generated"][:3]):
            print(f"  Q{i+1} difficulty: {q.get('difficulty', 'NOT SET')}")
        
        # Save new questions to database
        for i, q_data in enumerate(result_state["questions_generated"]):
            question = Question(
                test_session_id=test_session.id,
                question_text=q_data["question"],
                options=json.dumps(q_data["options"]),
                correct_answer=q_data["correct_answer"],
                difficulty=new_difficulty,  # ← Force new difficulty in DB
                question_number=len(existing_questions) + i + 1
            )
            db.add(question)
        
        db.commit()
        
        # Convert to MCQQuestion objects for response
        mcq_questions = []
        for q_data in result_state["questions_generated"]:
            question = MCQQuestion(
                question=q_data["question"],
                options=MCQOption(**q_data["options"]),
                correct_answer=q_data["correct_answer"],
                difficulty=new_difficulty  # ← Ensure response has correct difficulty
            )
            mcq_questions.append(question)
        
        return TestSessionResponse(
            session_id=test_session.id,
            questions=mcq_questions,
            current_difficulty=new_difficulty,  # ← Return new difficulty
            question_batch=test_session.current_batch + 1
        )
        
    except Exception as e:
        print(f"Error in continue_test: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating questions: {str(e)}")


@router.get("/test-results/{session_id}")
async def get_test_results(session_id: int, db: Session = Depends(get_db)):
    """Get complete test results"""
    
    test_session = db.query(TestSession).filter(TestSession.id == session_id).first()
    if not test_session:
        raise HTTPException(status_code=404, detail="Test session not found")
    
    questions = db.query(Question).filter(Question.test_session_id == session_id).all()
    
    total_questions = test_session.total_questions
    correct_answers = test_session.correct_answers
    percentage = (correct_answers / total_questions * 100) if total_questions > 0 else 0
    
    # Determine performance level
    if percentage >= 80:
        performance_level = "Excellent"
    elif percentage >= 60:
        performance_level = "Good"
    else:
        performance_level = "Needs Improvement"
    
    question_details = []
    for q in questions:
        if q.user_answer:  # Only include answered questions
            question_details.append({
                "question": q.question_text,
                "user_answer": q.user_answer,
                "correct_answer": q.correct_answer,
                "is_correct": q.is_correct,
                "difficulty": q.difficulty
            })
    
    return {
        "session_id": session_id,
        "total_questions": total_questions,
        "correct_answers": correct_answers,
        "percentage": percentage,
        "performance_level": performance_level,
        "final_difficulty": test_session.current_difficulty,
        "questions": question_details
    }
