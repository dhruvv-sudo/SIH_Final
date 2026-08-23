"""
Language model integration for generating responses.
"""

import os
import logging
import re
from typing import Optional, Dict, Any, List
import json

# Configure logging
logger = logging.getLogger(__name__)


class BaseLLM:
    """Base class for language models."""
    
    def generate_response(self, prompt: str, max_tokens: int = 512) -> str:
        """
        Generate a response to a prompt.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum number of tokens to generate
            
        Returns:
            Generated response
        """
        raise NotImplementedError("Subclasses must implement generate_response")


class OpenAIModel(BaseLLM):
    """OpenAI language model integration."""
    
    def __init__(
        self,
        model_name: str = "gpt-3.5-turbo",
        api_key: Optional[str] = None,
        temperature: float = 0.2
    ):
        """
        Initialize the OpenAI model.
        
        Args:
            model_name: Name of the OpenAI model
            api_key: OpenAI API key (defaults to OPENAI_API_KEY environment variable)
            temperature: Sampling temperature (0-1)
        """
        self.model_name = model_name
        self.temperature = temperature
        
        # Get API key
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            logger.warning("No OpenAI API key provided, model will not be functional")
        
        # Lazy import to avoid dependency issues
        try:
            import openai
            self.openai = openai
            self.openai.api_key = self.api_key
            self.available = True
        except ImportError:
            logger.warning("OpenAI package not installed, functionality will be limited")
            self.available = False
    
    def generate_response(self, prompt: str, max_tokens: int = 512) -> str:
        """
        Generate a response using the OpenAI API.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum number of tokens to generate
            
        Returns:
            Generated response
        """
        if not self.available or not self.api_key:
            return "OpenAI integration not available. Please check your API key and dependencies."
        
        try:
            response = self.openai.ChatCompletion.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that answers questions based on the provided context."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=max_tokens
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Error generating response with OpenAI: {e}")
            return f"Error generating response: {str(e)}"
    
    def generate_openai_response(self, prompt: str, max_tokens: int = 512) -> str:
        """Alias for generate_response for compatibility."""
        return self.generate_response(prompt, max_tokens)


class LocalLLM(BaseLLM):
    """Simple local language model for when no external API is available."""
    
    def __init__(self):
        """Initialize the local LLM."""
        self.available = True
    
    def generate_response(self, prompt: str, max_tokens: int = 512) -> str:
        """
        Generate a simple response based on retrieved context.
        
        Args:
            prompt: Input prompt containing context and query
            max_tokens: Maximum response length (ignored in this simple implementation)
            
        Returns:
            Generated response summarizing the context
        """
        if "Context:" not in prompt:
            logger.warning("Prompt missing required Context section")
            return "I don't have enough information to answer this question."

        try:
            context_part = prompt.split("Context:", 1)[1]
            if "Question:" in context_part:
                context_part, question_part = context_part.split("Question:", 1)
            else:
                question_part = ""
            question_part = question_part.split("\nAnswer:", 1)[0].strip()
            context_part = context_part.strip()

            if not question_part:
                question_part = prompt.split("Question:", 1)[1].split("\n", 1)[0].strip() if "Question:" in prompt else ""

            logger.info(f"Extracted context of length {len(context_part)} chars and question: {question_part}")

            if not context_part or len(context_part) < 20:
                logger.warning("No context found in prompt or context too short")
                return "I don't have enough information to answer this question."

            chunks = []
            for block in re.split(r"(?=\[Citation\s*\d+\])|(?=Document\s+\d+:)", context_part):
                part = block.strip()
                if not part:
                    continue
                if part.startswith("[Citation"):
                    part = re.sub(r"^\[Citation\s*\d+\]\s*", "", part)
                if "[Source:" in part:
                    part = part.split("[Source:", 1)[1]
                    if "]" in part:
                        part = part.split("]", 1)[1]
                part = part.strip()
                if part:
                    chunks.append(part)

            if not chunks:
                chunks = [context_part.strip()]

            logger.info(f"Extracted {len(chunks)} chunks from context")
            if not chunks or all(len(chunk.strip()) < 20 for chunk in chunks):
                logger.warning("No usable chunks found in context")
                return "I don't have enough information to answer this question."

            if any(term in question_part.lower() for term in ['summarize', 'summary', 'overview', 'main points']):
                return self._generate_summary(chunks)
            elif any(term in question_part.lower() for term in ['compare', 'contrast', 'difference between', 'similarities']):
                return self._generate_comparison(chunks, question_part)
            else:
                return self._generate_answer(chunks, question_part)

        except Exception as e:
            logger.error(f"Error generating response in LocalLLM: {e}", exc_info=True)
            return "I encountered an error while processing your question."
    
    def _generate_summary(self, chunks: List[str]) -> str:
        """Generate a summary from document chunks."""
        # Create a simple summary based on the chunks
        if not chunks:
            return "There isn't enough information to provide a summary."
        
        response = "Based on the provided documents, here's a summary:\n\n"
        
        # Look for key sentences in each chunk
        for i, chunk in enumerate(chunks[:3]):  # Limit to first 3 chunks
            # Extract first sentence or two from each chunk
            sentences = chunk.split('.')
            summary_sentences = '. '.join(sentences[:min(3, len(sentences))]) + '.'
            
            response += f"- {summary_sentences}\n\n"
        
        return response
    
    def _generate_comparison(self, chunks: List[str], question: str) -> str:
        """Generate a comparison from document chunks."""
        if len(chunks) < 2:
            return "I don't have enough different document sections to make a comparison."
        
        response = "Comparing the information in the documents:\n\n"
        
        # Add information from first two chunks
        response += f"First section discusses: {chunks[0][:200]}...\n\n"
        response += f"Second section covers: {chunks[1][:200]}...\n\n"
        
        response += "In comparing these sections, they both relate to the topic but focus on different aspects."
        
        return response
    
    def _generate_answer(self, chunks: List[str], question: str) -> str:
        """Generate an answer to a question from document chunks."""
        # Try to find a chunk that might contain the answer
        best_chunk = None
        best_score = 0
        
        # Create list of important words from the question
        question_words = []
        for token in question.split():
            cleaned = re.sub(r"[^a-z0-9]", "", token.lower())
            if len(cleaned) > 2:
                question_words.append(cleaned)

        for chunk in chunks:
            chunk_lower = re.sub(r"[^a-z0-9\s]", " ", chunk.lower())
            # Count how many question words appear in this chunk
            score = sum(1 for word in question_words if word and word in chunk_lower)
            if score > best_score:
                best_score = score
                best_chunk = chunk
        
        if best_chunk and best_score > 0:
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', best_chunk) if s.strip()]
            if sentences:
                relevant_text = ' '.join(sentences[:min(2, len(sentences))])
                if question_words:
                    for sentence in sentences:
                        lower_sentence = sentence.lower()
                        if any(word in lower_sentence for word in question_words):
                            relevant_text = sentence
                            break
                return relevant_text if relevant_text.endswith(('.', '!', '?')) else relevant_text + '.'

            return f"Based on the documents, {best_chunk[:200].strip()}"
        else:
            return "I don't have enough information to answer that specific question."
    
    def generate_huggingface_response(self, prompt: str, max_tokens: int = 512) -> str:
        """Alias for generate_response for compatibility."""
        return self.generate_response(prompt, max_tokens)


class GeminiLLM(BaseLLM):
    """Gemini language model integration using google-genai."""
    
    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-2.5-flash"):
        """
        Initialize the Gemini LLM.
        
        Args:
            api_key: Gemini API key. Defaults to GEMINI_API_KEY env var.
            model_name: Name of the Gemini model to use.
        """
        import google.genai
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            logger.warning("GEMINI_API_KEY not found in environment.")
        self.model_name = model_name
        
        # Disable type-checking errors for missing fields in google.genai for simplicity
        try:
            self.client = google.genai.Client(api_key=self.api_key)
        except Exception:
            self.client = None
            
        self.available = bool(self.api_key and self.client)
        
    def generate_response(self, prompt: str, max_tokens: int = 512) -> str:
        """
        Generate a response using Gemini.
        
        Args:
            prompt: Input prompt containing context and query
            max_tokens: Maximum response length
            
        Returns:
            Generated response
        """
        if not self.available:
            return "Gemini API key not configured. I don't have enough information to answer."
            
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={"max_output_tokens": max_tokens}
            )
            return response.text
        except Exception as e:
            logger.error(f"Gemini LLM error: {e}", exc_info=True)
            return "I'm sorry, I encountered an error while trying to answer your question."


class ChainOfThoughtLLM(BaseLLM):
    """LLM wrapper that applies chain-of-thought reasoning."""
    
    def __init__(self, base_llm: BaseLLM):
        """
        Initialize with a base LLM.
        
        Args:
            base_llm: The underlying LLM to use
        """
        self.base_llm = base_llm
        self.available = base_llm.available
    
    def generate_response(self, prompt: str, max_tokens: int = 512) -> str:
        """
        Generate a response using chain-of-thought reasoning.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated response with reasoning
        """
        logger.info("Generating response using Chain of Thought reasoning")
        
        # First pass: generate reasoning steps
        reasoning_response = self.base_llm.generate_response(prompt, max_tokens=max_tokens)
        
        # Extract reasoning
        reasoning = reasoning_response
        
        # Second pass: generate final answer based on reasoning
        final_prompt = prompt + "\n\n" + reasoning + "\n\nFinal answer:"
        final_response = self.base_llm.generate_response(final_prompt, max_tokens=max_tokens//2)
        
        # Format the complete response
        complete_response = f"""
Step-by-step reasoning:
{reasoning}

Therefore, my answer is:
{final_response}
"""
        
        return complete_response
    
    def generate_openai_response(self, prompt: str, max_tokens: int = 512) -> str:
        """Pass through to base LLM for OpenAI responses."""
        if hasattr(self.base_llm, "generate_openai_response"):
            return self.generate_response(prompt, max_tokens)
        return self.generate_response(prompt, max_tokens)
    
    def generate_huggingface_response(self, prompt: str, max_tokens: int = 512) -> str:
        """Pass through to base LLM for HuggingFace responses."""
        if hasattr(self.base_llm, "generate_huggingface_response"):
            return self.generate_response(prompt, max_tokens)
        return self.generate_response(prompt, max_tokens)


class ServerlessLLM(BaseLLM):
    """LLM implementation that uses serverless API endpoints for inference."""
    
    def __init__(
        self, 
        api_endpoint: Optional[str] = None,
        api_key: Optional[str] = None
    ):
        """
        Initialize the serverless LLM.
        
        Args:
            api_endpoint: Optional endpoint URL (defaults to HuggingFace inference API)
            api_key: API key for authentication
        """
        self.api_endpoint = api_endpoint or "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2"
        self.api_key = api_key or os.environ.get("HUGGINGFACE_API_KEY")
        self.headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        self.available = self.api_key is not None
    
    def generate_response(self, prompt: str, max_tokens: int = 512) -> str:
        """
        Generate a response using the serverless API.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum number of tokens to generate
            
        Returns:
            Generated response
        """
        if not self.available:
            return "Serverless LLM is not available. Please provide an API key."
        
        try:
            import requests
        except ImportError:
            return "Requests library not installed. Please install with `pip install requests`."
            
        # Create a properly formatted prompt for instruction-following models
        formatted_prompt = self._format_instruction_prompt(prompt)
        
        try:
            # Call the API
            payload = {
                "inputs": formatted_prompt,
                "parameters": {
                    "max_new_tokens": max_tokens,
                    "temperature": 0.1,
                    "top_p": 0.95,
                    "repetition_penalty": 1.15,
                    "do_sample": True
                }
            }
            
            response = requests.post(
                self.api_endpoint, 
                headers=self.headers, 
                json=payload,
                timeout=30
            )
            
            # Check for errors
            if response.status_code != 200:
                logger.error(f"API error: {response.status_code} - {response.text}")
                return f"Error calling API: {response.status_code}"
            
            # Parse response based on the API format
            try:
                # For HuggingFace Inference API
                result = response.json()
                if isinstance(result, list) and len(result) > 0 and "generated_text" in result[0]:
                    return result[0]["generated_text"].strip()
                elif isinstance(result, dict) and "generated_text" in result:
                    return result["generated_text"].strip()
                else:
                    return str(result)
            except Exception as e:
                logger.error(f"Error parsing API response: {e}")
                return f"Error parsing API response: {str(e)}"
                
        except Exception as e:
            logger.error(f"Error generating response with serverless LLM: {e}")
            return f"Error generating response: {str(e)}"
    
    def _format_instruction_prompt(self, prompt: str) -> str:
        """
        Format the prompt for instruction-following models.
        
        Args:
            prompt: Raw prompt with context and question
            
        Returns:
            Formatted prompt
        """
        # Extract context and question from RAG prompt
        context = ""
        question = prompt
        
        if "Context:" in prompt and "Question:" in prompt:
            context_parts = prompt.split("Context:")[1].split("Question:")[0].strip()
            question_part = prompt.split("Question:")[-1].strip()
            
            # Format for a Mistral-style instruction prompt
            return f"""<s>[INST] You are a helpful, accurate assistant. Please answer the following question using only the provided context. If the context doesn't contain the answer, say "I don't have enough information to answer that question."

Context:
{context_parts}

Question:
{question_part} [/INST]</s>"""
        else:
            # If not in expected format, use a simpler prompt
            return f"""<s>[INST] {prompt} [/INST]</s>"""
    
    def generate_huggingface_response(self, prompt: str, max_tokens: int = 512) -> str:
        """Alias for generate_response for compatibility."""
        return self.generate_response(prompt, max_tokens)


class HuggingFaceInferenceAPI(ServerlessLLM):
    """Specialized class for HuggingFace Inference API."""
    
    def __init__(
        self,
        model_name: str = "mistralai/Mistral-7B-Instruct-v0.2",
        api_key: Optional[str] = None
    ):
        """
        Initialize the HuggingFace Inference API client.
        
        Args:
            model_name: Model identifier on HuggingFace
            api_key: HuggingFace API token
        """
        api_endpoint = f"https://api-inference.huggingface.co/models/{model_name}"
        super().__init__(api_endpoint=api_endpoint, api_key=api_key)
        self.model_name = model_name


# Factory function to create LLM instances
def create_llm(
    model_type: str = "local",
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    **kwargs
) -> BaseLLM:
    """
    Create a language model instance.
    
    Args:
        model_type: Type of model ('openai', 'huggingface', 'serverless', 'local')
        model_name: Name of the model
        api_key: API key for the service
        **kwargs: Additional model parameters
        
    Returns:
        Language model instance
    """
    # Try to get config
    try:
        from config import LLM_MODEL_NAME, LLM_API_KEY, HUGGINGFACE_API_KEY, HUGGINGFACE_MODEL
        
        # Set defaults from config if not provided
        if model_name is None:
            if model_type == "openai":
                model_name = LLM_MODEL_NAME
            elif model_type in ["huggingface", "serverless"]:
                model_name = HUGGINGFACE_MODEL
        
        if api_key is None:
            if model_type == "openai":
                api_key = LLM_API_KEY
            elif model_type in ["huggingface", "serverless"]:
                api_key = HUGGINGFACE_API_KEY
    except (ImportError, AttributeError):
        # Use defaults if config not available
        if model_name is None:
            if model_type == "openai":
                model_name = "gpt-3.5-turbo"
            elif model_type in ["huggingface", "serverless"]:
                model_name = "mistralai/Mistral-7B-Instruct-v0.2"
    
    # Try to get API key from Streamlit secrets if available
    try:
        import streamlit as st
        if api_key is None and model_type == "openai":
            api_key = st.secrets.get("OPENAI_API_KEY")
        elif api_key is None and model_type in ["huggingface", "serverless"]:
            api_key = st.secrets.get("HUGGINGFACE_API_KEY")
    except:
        pass
        
    # Create model based on type
    if model_type.lower() == "openai":
        return OpenAIModel(model_name=model_name, api_key=api_key, **kwargs)
    elif model_type.lower() == "gemini":
        return GeminiLLM(model_name=model_name or "gemini-2.5-flash", api_key=api_key)
    elif model_type.lower() == "serverless":
        return HuggingFaceInferenceAPI(model_name=model_name, api_key=api_key)
    elif model_type.lower() in ["huggingface", "hf"]:
        return HuggingFaceInferenceAPI(model_name=model_name, api_key=api_key)
    else:
        # Default to local model
        return LocalLLM()


# Function to create a Chain of Thought wrapper around any LLM
def create_cot_llm(base_llm: Optional[BaseLLM] = None) -> ChainOfThoughtLLM:
    """
    Create a Chain of Thought wrapper around an LLM.
    
    Args:
        base_llm: Base LLM to wrap (creates a new one if None)
        
    Returns:
        Chain of Thought LLM wrapper
    """
    if base_llm is None:
        base_llm = create_llm()
    
    return ChainOfThoughtLLM(base_llm)