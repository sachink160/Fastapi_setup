"""
AI Chatbot implementation
"""

import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

from app.config import settings
from app.logger import get_logger
from app.ai_agents.rag import rag_service

logger = get_logger(__name__)


class ChatbotService:
    """AI Chatbot service"""
    
    def __init__(self):
        self.conversation_history = {}
        self.system_prompts = {
            "general": "You are a helpful AI assistant. Answer questions clearly and concisely.",
            "support": "You are a customer support AI assistant. Help users with their questions and provide solutions.",
            "technical": "You are a technical AI assistant. Provide detailed technical explanations and solutions.",
            "creative": "You are a creative AI assistant. Help with creative writing, brainstorming, and artistic tasks."
        }
    
    async def chat(
        self,
        user_id: str,
        message: str,
        chat_type: str = "general",
        use_rag: bool = False,
        rag_collection: str = "documents"
    ) -> Dict[str, Any]:
        """Process chat message and return response"""
        try:
            # Get conversation history
            if user_id not in self.conversation_history:
                self.conversation_history[user_id] = []
            
            # Add user message to history
            self.conversation_history[user_id].append({
                "role": "user",
                "content": message,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Prepare context
            context = self._prepare_context(user_id, chat_type)
            
            # Generate response
            if use_rag:
                # Use RAG for enhanced responses
                rag_result = await rag_service.rag_query(
                    message,
                    rag_collection,
                    n_results=3
                )
                response = rag_result["answer"]
                sources = rag_result["sources"]
            else:
                # Use regular chat
                response = await self._generate_chat_response(message, context)
                sources = []
            
            # Add assistant response to history
            self.conversation_history[user_id].append({
                "role": "assistant",
                "content": response,
                "timestamp": datetime.utcnow().isoformat(),
                "sources": sources
            })
            
            # Limit conversation history
            self._limit_conversation_history(user_id)
            
            return {
                "response": response,
                "sources": sources,
                "chat_type": chat_type,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Chat processing failed: {str(e)}")
            return {
                "response": "I'm sorry, I encountered an error while processing your message.",
                "sources": [],
                "chat_type": chat_type,
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def _prepare_context(self, user_id: str, chat_type: str) -> str:
        """Prepare context for chat"""
        system_prompt = self.system_prompts.get(chat_type, self.system_prompts["general"])
        
        # Get recent conversation history
        history = self.conversation_history.get(user_id, [])
        recent_history = history[-10:]  # Last 10 messages
        
        context = f"System: {system_prompt}\n\n"
        
        for msg in recent_history:
            role = "User" if msg["role"] == "user" else "Assistant"
            context += f"{role}: {msg['content']}\n"
        
        return context
    
    async def _generate_chat_response(self, message: str, context: str) -> str:
        """Generate chat response using AI model"""
        try:
            if settings.OPENAI_API_KEY:
                import openai
                
                response = await openai.ChatCompletion.acreate(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": context},
                        {"role": "user", "content": message}
                    ],
                    max_tokens=500,
                    temperature=0.7
                )
                return response.choices[0].message.content.strip()
            
            elif settings.ANTHROPIC_API_KEY:
                from anthropic import Anthropic
                
                client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
                response = await client.messages.create(
                    model="claude-3-sonnet-20240229",
                    max_tokens=500,
                    messages=[{"role": "user", "content": f"{context}\n\nUser: {message}"}]
                )
                return response.content[0].text.strip()
            
            else:
                # Fallback response
                return "I'm sorry, but I don't have access to an AI model at the moment. Please check the configuration."
                
        except Exception as e:
            logger.error(f"Failed to generate chat response: {str(e)}")
            return "I'm sorry, I couldn't generate a response at this time."
    
    def _limit_conversation_history(self, user_id: str, max_messages: int = 50):
        """Limit conversation history to prevent memory issues"""
        if user_id in self.conversation_history:
            if len(self.conversation_history[user_id]) > max_messages:
                self.conversation_history[user_id] = self.conversation_history[user_id][-max_messages:]
    
    def get_conversation_history(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Get conversation history for user"""
        if user_id not in self.conversation_history:
            return []
        
        history = self.conversation_history[user_id]
        return history[-limit:] if limit else history
    
    def clear_conversation_history(self, user_id: str) -> bool:
        """Clear conversation history for user"""
        try:
            if user_id in self.conversation_history:
                del self.conversation_history[user_id]
                logger.info(f"Cleared conversation history for user: {user_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to clear conversation history: {str(e)}")
            return False
    
    async def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of text"""
        try:
            if settings.OPENAI_API_KEY:
                import openai
                
                response = await openai.ChatCompletion.acreate(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "Analyze the sentiment of the given text and return a JSON response with 'sentiment' (positive/negative/neutral) and 'confidence' (0-1)."},
                        {"role": "user", "content": text}
                    ],
                    max_tokens=100,
                    temperature=0.3
                )
                
                result = json.loads(response.choices[0].message.content.strip())
                return result
            
            else:
                # Simple keyword-based sentiment analysis
                positive_words = ["good", "great", "excellent", "amazing", "wonderful", "fantastic", "love", "like"]
                negative_words = ["bad", "terrible", "awful", "hate", "dislike", "horrible", "worst", "sucks"]
                
                text_lower = text.lower()
                positive_count = sum(1 for word in positive_words if word in text_lower)
                negative_count = sum(1 for word in negative_words if word in text_lower)
                
                if positive_count > negative_count:
                    sentiment = "positive"
                    confidence = min(0.9, 0.5 + (positive_count - negative_count) * 0.1)
                elif negative_count > positive_count:
                    sentiment = "negative"
                    confidence = min(0.9, 0.5 + (negative_count - positive_count) * 0.1)
                else:
                    sentiment = "neutral"
                    confidence = 0.5
                
                return {"sentiment": sentiment, "confidence": confidence}
                
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {str(e)}")
            return {"sentiment": "neutral", "confidence": 0.0}
    
    async def summarize_text(self, text: str, max_length: int = 100) -> str:
        """Summarize text"""
        try:
            if settings.OPENAI_API_KEY:
                import openai
                
                response = await openai.ChatCompletion.acreate(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": f"Summarize the following text in no more than {max_length} characters:"},
                        {"role": "user", "content": text}
                    ],
                    max_tokens=max_length,
                    temperature=0.3
                )
                
                return response.choices[0].message.content.strip()
            
            else:
                # Simple extractive summarization
                sentences = text.split('.')
                if len(sentences) <= 2:
                    return text
                
                # Take first and last sentences
                summary = sentences[0] + ". " + sentences[-1] + "."
                return summary[:max_length]
                
        except Exception as e:
            logger.error(f"Text summarization failed: {str(e)}")
            return text[:max_length]


# Global chatbot service instance
chatbot_service = ChatbotService()
