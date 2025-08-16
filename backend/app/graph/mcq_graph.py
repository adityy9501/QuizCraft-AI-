from langgraph.graph import StateGraph, END
from typing import Dict, List, Any, TypedDict
import json
from ..services.vector_store import VectorStore
from ..services.mcq_generator import MCQGenerator
from ..schemas.mcq_schemas import MCQQuestion, MCQOption
from sqlalchemy.orm import Session

class MCQTestState(TypedDict):
    """State for MCQ test generation workflow"""
    document_id: int
    session_id: int
    difficulty: str
    current_difficulty: str
    questions_generated: List[Dict[str, Any]]
    existing_questions: List[str]
    context_chunks: List[str]
    continue_test: bool
    test_complete: bool
    correct_answers: int
    total_questions: int
    difficulty_adjusted: bool

class MCQTestGraph:
    def __init__(self, vector_store: VectorStore, mcq_generator: MCQGenerator, db_session: Session):
        self.vector_store = vector_store
        self.mcq_generator = mcq_generator
        self.db_session = db_session
        
        # Build the workflow graph
        self.workflow = StateGraph(MCQTestState)
        self._build_graph()
        self.app = self.workflow.compile()
    
    def _build_graph(self):
        """Build the LangGraph workflow"""
        
        # Add nodes
        self.workflow.add_node("retrieve_context", self.retrieve_context)
        self.workflow.add_node("generate_questions", self.generate_questions)
        self.workflow.add_node("finalize_test", self.finalize_test)
        
        # Set entry point and define flow
        self.workflow.set_entry_point("retrieve_context")
        self.workflow.add_edge("retrieve_context", "generate_questions")
        self.workflow.add_edge("generate_questions", "finalize_test")
        self.workflow.add_edge("finalize_test", END)
    
    def retrieve_context(self, state: MCQTestState) -> MCQTestState:
        """Retrieve relevant context from vector database"""
        print(f"Retrieving context for document {state['document_id']}")
        
        try:
            # Get random chunks for variety in questions
            context_chunks = self.vector_store.get_random_chunks(
                state["document_id"], k=5
            )
            
            if not context_chunks:
                print("No context chunks found, using fallback")
                context_chunks = ["Sample content for question generation"]
            
            state["context_chunks"] = context_chunks
            print(f"Retrieved {len(context_chunks)} context chunks")
            
        except Exception as e:
            print(f"Error retrieving context: {e}")
            state["context_chunks"] = ["Sample content for question generation"]
        
        return state
    
    def generate_questions(self, state: MCQTestState) -> MCQTestState:
        """Generate MCQ questions using current difficulty"""
        
        # Use the current difficulty from state
        current_difficulty = state["difficulty"]
        print(f"=== QUESTION GENERATION ===")
        print(f"Generating questions with difficulty: {current_difficulty}")
        print(f"Document ID: {state['document_id']}")
        print(f"Existing questions count: {len(state['existing_questions'])}")
        
        try:
            # Combine context chunks
            context = "\n\n".join(state["context_chunks"])
            
            # Generate questions with current difficulty
            questions = self.mcq_generator.generate_mcq_questions(
                context=context,
                difficulty=current_difficulty,
                num_questions=10,
                existing_questions=state["existing_questions"]
            )
            
            # Convert to dict format for storage
            questions_dict = []
            for q in questions:
                q_dict = {
                    "question": q.question,
                    "options": q.options.model_dump(),
                    "correct_answer": q.correct_answer,
                    "difficulty": current_difficulty  # Ensure consistency
                }
                questions_dict.append(q_dict)
            
            state["questions_generated"] = questions_dict
            
            # Update existing questions to prevent repetition
            state["existing_questions"].extend([q.question for q in questions])
            
            print(f"Successfully generated {len(questions_dict)} questions")
            print(f"First question difficulty: {questions_dict[0]['difficulty'] if questions_dict else 'None'}")
            
        except Exception as e:
            print(f"Error generating questions: {e}")
            # Generate fallback questions
            fallback_questions = self._generate_fallback_questions(current_difficulty)
            state["questions_generated"] = fallback_questions
        
        return state
    
    def finalize_test(self, state: MCQTestState) -> MCQTestState:
        """Finalize the test generation"""
        print(f"Finalizing test with {len(state['questions_generated'])} questions")
        
        state["test_complete"] = True
        return state
    
    def _generate_fallback_questions(self, difficulty: str) -> List[Dict[str, Any]]:
        """Generate fallback questions if main generation fails"""
        print(f"Generating fallback questions with difficulty: {difficulty}")
        
        fallback_questions = []
        
        # Simple fallback questions based on difficulty
        if difficulty == "easy":
            base_questions = [
                ("What is the main topic of this content?", "Educational material", "Entertainment", "Advertisement", "News"),
                ("According to the text, what type of information is provided?", "Relevant information", "Irrelevant data", "Personal opinions", "Random facts"),
                ("What can be concluded from this content?", "It contains useful information", "It is completely useless", "It is too complex", "It is outdated")
            ]
        elif difficulty == "medium":
            base_questions = [
                ("What is the primary focus of the presented material?", "Comprehensive information analysis", "Basic data collection", "Simple observation", "Random documentation"),
                ("How would you categorize the content structure?", "Well-organized and informative", "Poorly structured", "Completely random", "Overly simplified"),
                ("What level of understanding does this content require?", "Moderate analytical thinking", "No understanding needed", "Expert knowledge only", "Basic reading skills")
            ]
        else:  # hard
            base_questions = [
                ("What complex relationships can be inferred from this content?", "Multiple interconnected concepts requiring synthesis", "Simple cause-effect relationships", "No relationships present", "Only superficial connections"),
                ("How does this content contribute to advanced understanding?", "Provides deep analytical framework for complex problem-solving", "Offers basic information only", "Presents contradictory evidence", "Lacks substantial depth"),
                ("What critical thinking skills are required to analyze this material?", "Advanced synthesis and evaluation capabilities", "Basic comprehension only", "No special skills needed", "Memorization techniques only")
            ]
        
        for i, (question, option_a, option_b, option_c, option_d) in enumerate(base_questions):
            if i >= 10:  # Limit to 10 questions
                break
                
            fallback_q = {
                "question": question,
                "options": {
                    "A": option_a,
                    "B": option_b,
                    "C": option_c,
                    "D": option_d
                },
                "correct_answer": "A",
                "difficulty": difficulty
            }
            fallback_questions.append(fallback_q)
        
        # Fill remaining slots if needed
        while len(fallback_questions) < 10:
            idx = len(fallback_questions) + 1
            fallback_q = {
                "question": f"Question {idx}: Based on the content, what is the most accurate assessment?",
                "options": {
                    "A": "The content provides valuable educational information",
                    "B": "The content is irrelevant to learning objectives",
                    "C": "The content is too complex to understand",
                    "D": "The content lacks any meaningful structure"
                },
                "correct_answer": "A",
                "difficulty": difficulty
            }
            fallback_questions.append(fallback_q)
        
        return fallback_questions
    
    def run_test_cycle(self, initial_state: MCQTestState) -> MCQTestState:
        """Run a complete test generation cycle"""
        print(f"=== STARTING TEST CYCLE ===")
        print(f"Initial difficulty: {initial_state['difficulty']}")
        
        try:
            # Run the workflow
            result_state = self.app.invoke(initial_state, {"recursion_limit": 50})
            
            print(f"=== TEST CYCLE COMPLETED ===")
            print(f"Final difficulty: {result_state['difficulty']}")
            print(f"Questions generated: {len(result_state['questions_generated'])}")
            
            return result_state
            
        except Exception as e:
            print(f"Error in test cycle: {e}")
            # Return state with fallback questions
            initial_state["questions_generated"] = self._generate_fallback_questions(initial_state["difficulty"])
            initial_state["test_complete"] = True
            return initial_state
    
    def adjust_difficulty_for_continuation(self, state: MCQTestState, correct_answers: int, total_questions: int) -> MCQTestState:
        """Adjust difficulty for test continuation"""
        
        current_difficulty = state["difficulty"]
        
        print(f"=== DIFFICULTY ADJUSTMENT ===")
        print(f"Performance: {correct_answers}/{total_questions}")
        print(f"Current difficulty: {current_difficulty}")
        
        # Calculate new difficulty
        new_difficulty = self.mcq_generator.adjust_difficulty(
            correct_answers, total_questions, current_difficulty
        )
        
        print(f"New difficulty: {new_difficulty}")
        
        # Update state with new difficulty
        state["difficulty"] = new_difficulty
        state["current_difficulty"] = new_difficulty
        state["correct_answers"] = correct_answers
        state["total_questions"] = total_questions
        state["difficulty_adjusted"] = True
        
        return state
