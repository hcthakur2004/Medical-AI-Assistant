"""
LLM Service with Fallback Support
Provides Groq as primary LLM with Gemini as fallback
"""

import os
from typing import Optional
from loguru import logger
from langchain_core.language_models import BaseChatModel


class LLMService:
    """
    LLM Service with automatic fallback
    Primary: Groq (llama-3.3-70b-versatile)
    Fallback: Google Gemini (gemini-2.5-flash)
    """
    
    def __init__(self):
        self.primary_llm: Optional[BaseChatModel] = None
        self.fallback_llm: Optional[BaseChatModel] = None
        self.current_provider = None
        
        self._initialize_llms()
    
    def _initialize_llms(self):
        """Initialize both Groq and Gemini LLMs"""
        
        # Try to initialize Groq (Primary)
        try:
            from langchain_groq import ChatGroq
            groq_api_key = os.getenv("GROQ_API_KEY")
            groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
            
            if groq_api_key and groq_api_key != "your_groq_api_key_here":
                self.primary_llm = ChatGroq(
                    api_key=groq_api_key,
                    model=groq_model,
                    temperature=0.3
                )
                logger.info(f"✅ Groq LLM initialized: {groq_model}")
            else:
                logger.warning("⚠️ Groq API key not configured")
        except Exception as e:
            logger.warning(f"⚠️ Failed to initialize Groq: {str(e)}")
        
        # Initialize Gemini (Fallback)
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            google_api_key = os.getenv("GOOGLE_API_KEY")
            google_model = os.getenv("GOOGLE_MODEL", "gemini-2.5-flash")
            
            if google_api_key:
                self.fallback_llm = ChatGoogleGenerativeAI(
                    model=google_model,
                    temperature=0.3,
                    google_api_key=google_api_key
                )
                logger.info(f"✅ Gemini LLM initialized (fallback): {google_model}")
            else:
                logger.error("❌ Gemini API key not configured")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Gemini: {str(e)}")
    
    def get_llm(self) -> BaseChatModel:
        """
        Get the active LLM (with automatic fallback)
        Returns Groq if available, otherwise Gemini
        """
        if self.primary_llm:
            self.current_provider = "Groq"
            logger.debug("Using Groq LLM")
            return self.primary_llm
        elif self.fallback_llm:
            self.current_provider = "Gemini"
            logger.warning("⚠️ Using Gemini fallback (Groq not available)")
            return self.fallback_llm
        else:
            raise RuntimeError("❌ No LLM available! Both Groq and Gemini failed to initialize.")
    
    def invoke_with_fallback(self, messages, **kwargs):
        """
        Invoke LLM with automatic fallback on failure
        Tries Groq first, falls back to Gemini if it fails
        """
        # Try primary (Groq)
        if self.primary_llm:
            try:
                logger.debug("Invoking Groq LLM...")
                response = self.primary_llm.invoke(messages, **kwargs)
                self.current_provider = "Groq"
                return response
            except Exception as e:
                logger.warning(f"⚠️ Groq failed: {str(e)}, falling back to Gemini...")
        
        # Fallback to Gemini
        if self.fallback_llm:
            try:
                logger.info("Using Gemini fallback...")
                response = self.fallback_llm.invoke(messages, **kwargs)
                self.current_provider = "Gemini"
                return response
            except Exception as e:
                logger.error(f"❌ Gemini also failed: {str(e)}")
                raise RuntimeError(f"Both LLMs failed. Groq error: {str(e)}")
        else:
            raise RuntimeError("❌ No fallback LLM available!")
    
    def get_status(self) -> dict:
        """Get status of both LLMs"""
        return {
            "primary": {
                "provider": "Groq",
                "available": self.primary_llm is not None,
                "model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
            },
            "fallback": {
                "provider": "Gemini",
                "available": self.fallback_llm is not None,
                "model": os.getenv("GOOGLE_MODEL", "gemini-2.5-flash")
            },
            "current_provider": self.current_provider
        }


# Singleton instance
_llm_service = None

def get_llm_service() -> LLMService:
    """Get or create LLM service singleton"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
