# backend/app/llm/gemini_client.py
import os
import json
import google.generativeai as genai
from typing import Dict, Any

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

if not GEMINI_API_KEY:
    raise RuntimeError("Set GEMINI_API_KEY environment variable")

genai.configure(api_key=GEMINI_API_KEY)

def generate_structured_json(prompt: str, schema_hint: str = None, max_output_tokens: int = 10000, history: list = None) -> Dict[str, Any]:
    """
    Calls Gemini and requests a JSON-serializable response.
    We add a schema_hint to encourage JSON output.
    If history is provided, uses chat mode with conversation context.
    Returns parsed JSON (or raises ValueError on parse errors).
    """
    # Use the modern Gemini API with relaxed safety settings
    from google.generativeai.types import HarmCategory, HarmBlockThreshold
    
    safety_settings = {
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }
    
    generation_config = genai.types.GenerationConfig(
        temperature=0.2,  # Lower temperature for more consistent JSON
        max_output_tokens=max_output_tokens,
        response_mime_type="application/json",  # Request JSON response
    )
    
    model = genai.GenerativeModel(
        model_name=GEMINI_MODEL,
        generation_config=generation_config,
        safety_settings=safety_settings
    )
    
    # Build system instruction
    system_instruction = (
        "You are a helpful AI assistant analyzing transaction data for a financial fraud detection system. "
        "Your task is to provide analytical insights in JSON format."
    )
    
    if schema_hint:
        system_instruction += f" Return ONLY valid JSON matching this schema: {schema_hint}"
    
    system_instruction += " Return your response as valid JSON only, no other text."
    
    # If history is provided, use chat mode
    if history and len(history) > 0:
        chat = model.start_chat(history=[])
        
        # Add conversation history
        for msg in history:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            # Map roles: "assistant" -> "model", "user" -> "user"
            if role == "assistant":
                chat.history.append({"role": "model", "parts": [content]})
            elif role == "user":
                chat.history.append({"role": "user", "parts": [content]})
            # Skip "system" role as Gemini handles it differently
        
        # Send current prompt with system instruction prepended
        full_prompt = f"{system_instruction}\n\n{prompt}"
        response = chat.send_message(full_prompt)
    else:
        # No history, use simple generate_content
        full_prompt = f"{system_instruction}\n\n{prompt}"
        response = model.generate_content(full_prompt)

    # Extract raw text with better error handling
    text = ""
    try:
        text = response.text
    except Exception as e:
        # Check if response was blocked
        if hasattr(response, 'candidates') and response.candidates:
            candidate = response.candidates[0]
            finish_reason = getattr(candidate, 'finish_reason', None)
            safety_ratings = getattr(candidate, 'safety_ratings', [])
            
            error_msg = f"Gemini response blocked or invalid. Finish reason: {finish_reason}"
            if safety_ratings:
                error_msg += f". Safety ratings: {safety_ratings}"
            raise ValueError(error_msg)
        else:
            raise ValueError(f"Failed to extract text from Gemini response: {str(e)}")
    
    if not text:
        raise ValueError("Empty response from Gemini")

    # Try parse JSON
    try:
        parsed = json.loads(text)
        
        # Ensure we return a dict, not a list
        if isinstance(parsed, list):
            # If it's a list with one item and that item is a dict, use it
            if len(parsed) == 1 and isinstance(parsed[0], dict):
                return parsed[0]
            # Otherwise wrap in a dict
            return {"items": parsed}
        
        return parsed
    except json.JSONDecodeError as e:
        # attempt to extract JSON substring heuristically
        import re
        m = re.search(r"(\{.*?\})", text, re.S)
        if m:
            try:
                parsed = json.loads(m.group(1))
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass
        raise ValueError(f"Failed to parse JSON from LLM output. Raw: {text[:500]}") from e
