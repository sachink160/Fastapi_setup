"""
AI tools and utilities
"""

import asyncio
import json
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime, timedelta
import requests
from pathlib import Path

from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)


class AITools:
    """AI tools and utilities"""
    
    def __init__(self):
        self.tools = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """Register default AI tools"""
        self.register_tool("get_weather", self.get_weather)
        self.register_tool("calculate", self.calculate)
        self.register_tool("get_time", self.get_time)
        self.register_tool("search_web", self.search_web)
        self.register_tool("translate_text", self.translate_text)
        self.register_tool("generate_qr_code", self.generate_qr_code)
        self.register_tool("get_random_fact", self.get_random_fact)
    
    def register_tool(self, name: str, func: Callable):
        """Register a new AI tool"""
        self.tools[name] = func
        logger.info(f"Registered AI tool: {name}")
    
    def get_available_tools(self) -> List[str]:
        """Get list of available tools"""
        return list(self.tools.keys())
    
    async def execute_tool(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """Execute a tool by name"""
        try:
            if tool_name not in self.tools:
                return {
                    "success": False,
                    "error": f"Tool '{tool_name}' not found",
                    "available_tools": self.get_available_tools()
                }
            
            tool_func = self.tools[tool_name]
            result = await tool_func(**kwargs) if asyncio.iscoroutinefunction(tool_func) else tool_func(**kwargs)
            
            return {
                "success": True,
                "result": result,
                "tool": tool_name
            }
            
        except Exception as e:
            logger.error(f"Tool execution failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "tool": tool_name
            }
    
    async def get_weather(self, location: str, units: str = "metric") -> Dict[str, Any]:
        """Get weather information for a location"""
        try:
            # This would typically use a weather API like OpenWeatherMap
            # For demo purposes, returning mock data
            return {
                "location": location,
                "temperature": "22°C",
                "description": "Partly cloudy",
                "humidity": "65%",
                "wind_speed": "10 km/h",
                "units": units
            }
        except Exception as e:
            logger.error(f"Weather tool error: {str(e)}")
            return {"error": "Failed to get weather data"}
    
    async def calculate(self, expression: str) -> Dict[str, Any]:
        """Calculate mathematical expression"""
        try:
            # Simple calculator - in production, use a proper math parser
            allowed_chars = set("0123456789+-*/.() ")
            if not all(c in allowed_chars for c in expression):
                return {"error": "Invalid characters in expression"}
            
            result = eval(expression)
            return {
                "expression": expression,
                "result": result
            }
        except Exception as e:
            return {"error": f"Calculation failed: {str(e)}"}
    
    async def get_time(self, timezone: str = "UTC") -> Dict[str, Any]:
        """Get current time for timezone"""
        try:
            from datetime import datetime
            import pytz
            
            if timezone == "UTC":
                now = datetime.utcnow()
            else:
                tz = pytz.timezone(timezone)
                now = datetime.now(tz)
            
            return {
                "timezone": timezone,
                "time": now.strftime("%Y-%m-%d %H:%M:%S"),
                "timestamp": now.timestamp()
            }
        except Exception as e:
            logger.error(f"Time tool error: {str(e)}")
            return {"error": f"Failed to get time for {timezone}"}
    
    async def search_web(self, query: str, num_results: int = 5) -> Dict[str, Any]:
        """Search the web for information"""
        try:
            # This would typically use a search API like Google Custom Search
            # For demo purposes, returning mock data
            return {
                "query": query,
                "results": [
                    {
                        "title": f"Search result {i+1} for '{query}'",
                        "url": f"https://example.com/result{i+1}",
                        "snippet": f"This is a sample search result for '{query}'..."
                    }
                    for i in range(num_results)
                ]
            }
        except Exception as e:
            logger.error(f"Web search tool error: {str(e)}")
            return {"error": "Failed to search the web"}
    
    async def translate_text(self, text: str, target_language: str = "en") -> Dict[str, Any]:
        """Translate text to target language"""
        try:
            # This would typically use a translation API like Google Translate
            # For demo purposes, returning mock translation
            return {
                "original_text": text,
                "translated_text": f"[{target_language}] {text}",
                "target_language": target_language,
                "source_language": "auto"
            }
        except Exception as e:
            logger.error(f"Translation tool error: {str(e)}")
            return {"error": "Failed to translate text"}
    
    async def generate_qr_code(self, data: str, size: int = 200) -> Dict[str, Any]:
        """Generate QR code for data"""
        try:
            import qrcode
            from io import BytesIO
            import base64
            
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(data)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Convert to base64
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            img_str = base64.b64encode(buffer.getvalue()).decode()
            
            return {
                "data": data,
                "qr_code": f"data:image/png;base64,{img_str}",
                "size": size
            }
        except ImportError:
            return {"error": "qrcode library not installed"}
        except Exception as e:
            logger.error(f"QR code generation error: {str(e)}")
            return {"error": "Failed to generate QR code"}
    
    async def get_random_fact(self) -> Dict[str, Any]:
        """Get a random interesting fact"""
        try:
            # This would typically use a facts API
            facts = [
                "The human brain contains approximately 86 billion neurons.",
                "A group of flamingos is called a 'flamboyance'.",
                "Honey never spoils - archaeologists have found edible honey in ancient Egyptian tombs.",
                "The shortest war in history lasted only 38-45 minutes.",
                "Octopuses have three hearts and blue blood.",
                "A single cloud can weigh more than a million pounds.",
                "Bananas are berries, but strawberries aren't.",
                "The Great Wall of China is not visible from space with the naked eye.",
                "Wombat poop is cube-shaped.",
                "A group of owls is called a 'parliament'."
            ]
            
            import random
            fact = random.choice(facts)
            
            return {
                "fact": fact,
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Random fact tool error: {str(e)}")
            return {"error": "Failed to get random fact"}
    
    def get_tool_schema(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """Get JSON schema for a tool"""
        schemas = {
            "get_weather": {
                "name": "get_weather",
                "description": "Get weather information for a location",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {"type": "string", "description": "Location to get weather for"},
                        "units": {"type": "string", "enum": ["metric", "imperial"], "default": "metric"}
                    },
                    "required": ["location"]
                }
            },
            "calculate": {
                "name": "calculate",
                "description": "Calculate mathematical expressions",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {"type": "string", "description": "Mathematical expression to calculate"}
                    },
                    "required": ["expression"]
                }
            },
            "get_time": {
                "name": "get_time",
                "description": "Get current time for a timezone",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "timezone": {"type": "string", "description": "Timezone (e.g., 'UTC', 'America/New_York')", "default": "UTC"}
                    }
                }
            },
            "search_web": {
                "name": "search_web",
                "description": "Search the web for information",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "num_results": {"type": "integer", "description": "Number of results to return", "default": 5}
                    },
                    "required": ["query"]
                }
            },
            "translate_text": {
                "name": "translate_text",
                "description": "Translate text to target language",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Text to translate"},
                        "target_language": {"type": "string", "description": "Target language code", "default": "en"}
                    },
                    "required": ["text"]
                }
            },
            "generate_qr_code": {
                "name": "generate_qr_code",
                "description": "Generate QR code for data",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "data": {"type": "string", "description": "Data to encode in QR code"},
                        "size": {"type": "integer", "description": "QR code size in pixels", "default": 200}
                    },
                    "required": ["data"]
                }
            },
            "get_random_fact": {
                "name": "get_random_fact",
                "description": "Get a random interesting fact",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }
        }
        
        return schemas.get(tool_name)
    
    def get_all_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get schemas for all available tools"""
        return [self.get_tool_schema(tool_name) for tool_name in self.get_available_tools()]


# Global AI tools instance
ai_tools = AITools()
