import chromadb
from chromadb.config import Settings
import os
from typing import List, Dict
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv

load_dotenv()

class VectorStore:
    def __init__(self):
        self.persist_directory = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db")
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001",
            google_api_key=os.getenv("GOOGLE_API_KEY")
        )
        
        self.client = chromadb.PersistentClient(path=self.persist_directory)
        
    def create_collection(self, document_id: int):
        """Create a collection for a specific document"""
        collection_name = f"doc_{document_id}"
        try:
            collection = self.client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            return collection
        except Exception:
            
            return self.client.get_collection(collection_name)
    
    def add_documents(self, document_id: int, text_chunks: List[str]):
        """Add document chunks to vector store"""
        collection = self.create_collection(document_id)
        
        
        embeddings = self.embeddings.embed_documents(text_chunks)
        
        
        ids = [f"chunk_{i}" for i in range(len(text_chunks))]
        collection.add(
            documents=text_chunks,
            embeddings=embeddings,
            ids=ids
        )
        
    def similarity_search(self, document_id: int, query: str, k: int = 5) -> List[str]:
        """Search for similar documents"""
        collection_name = f"doc_{document_id}"
        try:
            collection = self.client.get_collection(collection_name)
            query_embedding = self.embeddings.embed_query(query)
            
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=k
            )
            
            return results["documents"][0] if results["documents"] else []
        except Exception as e:
            print(f"Error in similarity search: {e}")
            return []
    
    def get_random_chunks(self, document_id: int, k: int = 3) -> List[str]:
        """Get random chunks for question generation"""
        collection_name = f"doc_{document_id}"
        try:
            collection = self.client.get_collection(collection_name)
            
            all_docs = collection.get()
            if all_docs["documents"]:
                import random
                return random.sample(all_docs["documents"], min(k, len(all_docs["documents"])))
            return []
        except Exception as e:
            print(f"Error getting random chunks: {e}")
            return []
