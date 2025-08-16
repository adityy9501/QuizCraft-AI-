from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api.routes import router
from .models.database import create_tables
import os
from dotenv import load_dotenv

load_dotenv()

create_tables()

app = FastAPI(
    title="MCQ RAG Test Generator",
    description="Adaptive MCQ test generation using RAG and LangGraph",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(router, prefix="/api/v1")

@app.get("/")
async def root():
    return {"message": "MCQ RAG Test Generator API", "version": "1.0.0"}



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

