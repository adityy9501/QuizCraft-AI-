from langchain_google_genai import GoogleGenerativeAI
from typing import List, Dict
import json
import re
from ..schemas.mcq_schemas import MCQQuestion, MCQOption
import os

class MCQGenerator:
    def __init__(self):
        self.llm = GoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0.7,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
         
         
            
            transport="rest",  
        )
        
    def get_difficulty_prompt(self, difficulty: str) -> str:
        """Get difficulty-specific prompt modifications"""
        prompts = {
            "easy": "Create basic, straightforward questions that test fundamental understanding. Use simple vocabulary and direct concepts.",
            "medium": "Create moderately challenging questions that require some analysis and connection of concepts.",
            "hard": "Create complex questions that require deep understanding, critical thinking, and synthesis of multiple concepts."
        }
        return prompts.get(difficulty, prompts["medium"])
    
    def generate_mcq_questions(self, context: str, difficulty: str, num_questions: int = 10, 
                         existing_questions: List[str] = None) -> List[MCQQuestion]:
        """Generate MCQ questions from context"""
    
        existing_q_text = ""
        if existing_questions:
            existing_q_text = f"\nDo NOT repeat these questions:\n" + "\n".join([f"- {q}" for q in existing_questions])
    
        difficulty_instruction = self.get_difficulty_prompt(difficulty)
    
    
        prompt = f"""Generate {num_questions} multiple choice questions based on this context.

    CONTEXT:
    {context[:2000]}

    DIFFICULTY: {difficulty}
    {difficulty_instruction}

    {existing_q_text}

    Return ONLY a valid JSON object in this exact format:
    {{
    "questions": [
        {{
        "question": "What is the main topic discussed?",
        "options": {{
            "A": "First option",
            "B": "Second option", 
            "C": "Third option",
            "D": "Fourth option"
        }},
        "correct_answer": "A",
        "difficulty": "{difficulty}"
        }}
    ]
    }}

    Generate exactly {num_questions} questions in valid JSON:"""
    
        try:
            response = self.llm.invoke(prompt)
        
        # Handle response type
            if hasattr(response, 'content'):
                response_text = response.content
            else:
                response_text = str(response)
        
            print(f"Full AI Response: {response_text}")
        
        #    Clean the response text
            response_text = response_text.strip()
        
        # Remove markdown code blocks if present
            if "```" in response_text:
                response_text = re.sub(r'```json\s*', '', response_text)
                response_text = re.sub(r'```', '', response_text)
        
        # Remove any text before the first {
            start_idx = response_text.find('{')
            if start_idx != -1:
                response_text = response_text[start_idx:]
        
        # Remove any text after the last }
            end_idx = response_text.rfind('}')
            if end_idx != -1:
                response_text = response_text[:end_idx + 1]
        
            print(f"Cleaned JSON: {response_text}")
        
        # Parse JSON
            data = json.loads(response_text)
        
            if "questions" not in data:
                raise Exception("No 'questions' key found in response")
        
            questions = []
            for i, q_data in enumerate(data.get("questions", [])):
                try:
                    if not all(key in q_data for key in ["question", "options", "correct_answer"]):
                        print(f"Skipping incomplete question {i}: {q_data}")
                        continue
                
                    question = MCQQuestion(
                        question=q_data["question"],
                        options=MCQOption(**q_data["options"]),
                        correct_answer=q_data["correct_answer"],
                        difficulty=difficulty
                        )
                    questions.append(question)
                except Exception as e:
                    print(f"Error processing question {i}: {e}")
                    continue
        
            if len(questions) == 0:
                raise Exception("No valid questions generated")
        
            return questions[:num_questions]
        
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            print(f"Response text: {response_text}")
            return self._generate_fallback_questions(context, difficulty, num_questions)
        except Exception as e:
            print(f"Error generating questions: {e}")
            return self._generate_fallback_questions(context, difficulty, num_questions)


    def _generate_fallback_questions(self, context: str, difficulty: str, num_questions: int) -> List[MCQQuestion]:
        """Generate fallback questions if main generation fails"""
        fallback_questions = []
        
        # Simple fallback implementation
        words = context.split()[:100]  # First 100 words
        context_snippet = " ".join(words)
        
        for i in range(min(num_questions, 3)):  # Generate up to 3 fallback questions
            question = MCQQuestion(
                question=f"Based on the content, what is a key concept mentioned? (Question {i+1})",
                options=MCQOption(
                    A="Concept A from the text",
                    B="Concept B from the text", 
                    C="Concept C from the text",
                    D="Concept D from the text"
                ),
                correct_answer="A",
                difficulty=difficulty
            )
            fallback_questions.append(question)
        
        return fallback_questions
    
    # def adjust_difficulty(self, score: int, total_questions: int, current_difficulty: str) -> str:
    #     """Adjust difficulty based on performance"""
    #     percentage = (score / 10) * 100
        
    #     if percentage >= 80:  # High performance
    #         if current_difficulty == "easy":
    #             return "medium"
    #         elif current_difficulty == "medium":
    #             return "hard"
    #         else:
    #             return "hard"
    #     elif percentage <= 60 and percentage>30:  # Medium performance
    #         return "medium"
    #     else:  # Low performance
    #         if current_difficulty == "hard":
    #             return "medium"
    #         elif current_difficulty == "medium":
    #             return "easy"
    #         else:
    #             return "easy"
    def adjust_difficulty(self, score: int, total_questions: int, current_difficulty: str) -> str:
        """Calculate next difficulty level based on score"""
        percentage = (score / total_questions) * 100
            
        if percentage >= 70:
            return "hard"
        elif percentage < 40:
            return "easy"
        else:
            return "medium"
