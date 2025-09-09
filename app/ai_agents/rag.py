"""
Retrieval-Augmented Generation (RAG) implementation
"""

import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
import json
import openai
from anthropic import Anthropic
import chromadb
from chromadb.config import Settings
import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)


class RAGService:
    """Retrieval-Augmented Generation service"""
    
    def __init__(self):
        self.openai_client = None
        self.anthropic_client = None
        self.embedding_model = None
        self.vector_db = None
        
        # Initialize clients
        if settings.OPENAI_API_KEY:
            openai.api_key = settings.OPENAI_API_KEY
            self.openai_client = openai
        
        if settings.ANTHROPIC_API_KEY:
            self.anthropic_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        
        # Initialize embedding model
        try:
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            logger.error(f"Failed to load embedding model: {str(e)}")
        
        # Initialize vector database
        try:
            self.vector_db = chromadb.Client(Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory="./chroma_db"
            ))
        except Exception as e:
            logger.error(f"Failed to initialize vector database: {str(e)}")
    
    async def add_documents(self, documents: List[Dict[str, Any]], collection_name: str = "documents"):
        """Add documents to the vector database"""
        try:
            if not self.vector_db or not self.embedding_model:
                raise Exception("Vector database or embedding model not initialized")
            
            # Get or create collection
            try:
                collection = self.vector_db.get_collection(collection_name)
            except:
                collection = self.vector_db.create_collection(collection_name)
            
            # Process documents
            texts = []
            metadatas = []
            ids = []
            
            for i, doc in enumerate(documents):
                texts.append(doc["content"])
                metadatas.append(doc.get("metadata", {}))
                ids.append(doc.get("id", f"doc_{i}"))
            
            # Generate embeddings
            embeddings = self.embedding_model.encode(texts).tolist()
            
            # Add to collection
            collection.add(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(documents)} documents to collection {collection_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add documents: {str(e)}")
            return False
    
    async def search_documents(
        self,
        query: str,
        collection_name: str = "documents",
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for relevant documents"""
        try:
            if not self.vector_db or not self.embedding_model:
                raise Exception("Vector database or embedding model not initialized")
            
            collection = self.vector_db.get_collection(collection_name)
            
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query]).tolist()[0]
            
            # Search
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            
            # Format results
            documents = []
            for i in range(len(results["documents"][0])):
                documents.append({
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i]
                })
            
            return documents
            
        except Exception as e:
            logger.error(f"Failed to search documents: {str(e)}")
            return []
    
    async def generate_response(
        self,
        query: str,
        context_documents: List[Dict[str, Any]],
        model: str = "gpt-3.5-turbo",
        max_tokens: int = 500
    ) -> str:
        """Generate response using RAG"""
        try:
            # Prepare context
            context = "\n\n".join([doc["content"] for doc in context_documents])
            
            # Prepare prompt
            prompt = f"""Based on the following context, answer the user's question.

Context:
{context}

Question: {query}

Answer:"""
            
            if self.openai_client and model.startswith("gpt"):
                # Use OpenAI
                response = await self.openai_client.ChatCompletion.acreate(
                    model=model,
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that answers questions based on the provided context."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=max_tokens,
                    temperature=0.7
                )
                return response.choices[0].message.content.strip()
            
            elif self.anthropic_client and model.startswith("claude"):
                # Use Anthropic
                response = await self.anthropic_client.messages.create(
                    model=model,
                    max_tokens=max_tokens,
                    messages=[{"role": "user", "content": prompt}]
                )
                return response.content[0].text.strip()
            
            else:
                raise Exception("No AI model available")
                
        except Exception as e:
            logger.error(f"Failed to generate response: {str(e)}")
            return "I'm sorry, I couldn't generate a response at this time."
    
    async def rag_query(
        self,
        query: str,
        collection_name: str = "documents",
        n_results: int = 5,
        model: str = "gpt-3.5-turbo"
    ) -> Dict[str, Any]:
        """Complete RAG query: search + generate"""
        try:
            # Search for relevant documents
            documents = await self.search_documents(query, collection_name, n_results)
            
            if not documents:
                return {
                    "answer": "I couldn't find any relevant information to answer your question.",
                    "sources": [],
                    "query": query
                }
            
            # Generate response
            answer = await self.generate_response(query, documents, model)
            
            return {
                "answer": answer,
                "sources": documents,
                "query": query
            }
            
        except Exception as e:
            logger.error(f"RAG query failed: {str(e)}")
            return {
                "answer": "I'm sorry, I encountered an error while processing your question.",
                "sources": [],
                "query": query
            }
    
    async def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection"""
        try:
            if not self.vector_db:
                return False
            
            self.vector_db.delete_collection(collection_name)
            logger.info(f"Deleted collection: {collection_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete collection: {str(e)}")
            return False
    
    async def get_collection_info(self, collection_name: str) -> Optional[Dict[str, Any]]:
        """Get collection information"""
        try:
            if not self.vector_db:
                return None
            
            collection = self.vector_db.get_collection(collection_name)
            count = collection.count()
            
            return {
                "name": collection_name,
                "document_count": count
            }
            
        except Exception as e:
            logger.error(f"Failed to get collection info: {str(e)}")
            return None


# Global RAG service instance
rag_service = RAGService()
