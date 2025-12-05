"""
Summarizer module for generating email summaries.

Provides abstract base class and concrete implementations for OpenAI-based
and fallback summarization strategies.
"""

import os
import re
from abc import ABC, abstractmethod
from typing import Optional


class Summarizer(ABC):
    """Abstract base class for email summarization."""
    
    @abstractmethod
    def summarize(self, text: str) -> str:
        """
        Generate a summary of the provided text.
        
        Args:
            text: The email body text to summarize
            
        Returns:
            A concise summary string (1-3 sentences)
            
        Raises:
            Exception: If summarization fails
        """
        pass


class OpenAISummarizer(Summarizer):
    """OpenAI-based summarization using GPT-3.5-turbo."""
    
    def __init__(self, api_key: str):
        """
        Initialize OpenAI summarizer.
        
        Args:
            api_key: OpenAI API key for authentication
        """
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "openai library is required for OpenAISummarizer. "
                "Install it with: pip install openai"
            )
        
        self.client = OpenAI(api_key=api_key)
        self.model = "gpt-3.5-turbo"
        self.system_prompt = "Summarize the following email in 1-3 sentences."
        self.max_tokens = 150
        self.temperature = 0.3
    
    def summarize(self, text: str) -> str:
        """
        Generate a summary using OpenAI API.
        
        Args:
            text: The email body text to summarize
            
        Returns:
            A concise summary string (1-3 sentences)
            
        Raises:
            Exception: If API call fails
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": text}
                ],
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            summary = response.choices[0].message.content.strip()
            return summary
            
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")


class FallbackSummarizer(Summarizer):
    """Deterministic local summarization without external dependencies."""
    
    def __init__(self):
        """Initialize fallback summarizer."""
        self.max_chars = 200
        self.max_sentences = 3
    
    def summarize(self, text: str) -> str:
        """
        Generate a summary using deterministic sentence extraction.
        
        Extracts the first 3 sentences from the text, truncating to ~200 characters.
        
        Args:
            text: The email body text to summarize
            
        Returns:
            A concise summary string (1-3 sentences)
        """
        if not text or not text.strip():
            return "Empty email body."
        
        # Clean up the text
        text = text.strip()
        
        # Split into sentences using basic sentence boundary detection
        # Look for periods, exclamation marks, or question marks followed by space or end
        sentence_pattern = r'[.!?]+(?:\s+|$)'
        sentences = re.split(sentence_pattern, text)
        
        # Filter out empty sentences
        sentences = [s.strip() for s in sentences if s.strip()]
        
        # Handle edge case: if no sentences found (e.g., text is just punctuation)
        if not sentences:
            return "Empty email body."
        
        # Take first N sentences
        selected_sentences = sentences[:self.max_sentences]
        
        # Join sentences back together
        summary = '. '.join(selected_sentences)
        
        # Ensure it ends with a period
        if summary and not summary.endswith(('.', '!', '?')):
            summary += '.'
        
        # Truncate to max characters if needed
        if len(summary) > self.max_chars:
            summary = summary[:self.max_chars].rsplit(' ', 1)[0] + '...'
        
        return summary


def get_summarizer(provider: Optional[str] = None) -> Summarizer:
    """
    Factory function to get the appropriate summarizer instance.
    
    Args:
        provider: Optional provider specification ("openai" or "fallback").
                 If None, auto-detects based on OPENAI_API_KEY environment variable.
    
    Returns:
        A Summarizer instance (OpenAISummarizer or FallbackSummarizer)
        
    Raises:
        ValueError: If provider is "openai" but OPENAI_API_KEY is not set
        ValueError: If provider is an invalid value
    """
    api_key = os.environ.get('OPENAI_API_KEY')
    
    # Auto-detect if provider not specified
    if provider is None:
        if api_key:
            provider = "openai"
        else:
            provider = "fallback"
    
    # Validate and create summarizer
    if provider == "openai":
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY environment variable must be set to use OpenAI provider"
            )
        return OpenAISummarizer(api_key)
    
    elif provider == "fallback":
        return FallbackSummarizer()
    
    else:
        raise ValueError(
            f"Invalid provider: {provider}. Must be 'openai' or 'fallback'"
        )
