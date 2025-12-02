#!/usr/bin/env python3
"""Debug script to test Ollama JSON responses."""

import asyncio
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reasoning import OllamaManager, TaskType, OllamaPrompts


async def test_ollama_response():
    """Test what Ollama actually returns."""
    print("Testing Ollama JSON response...")
    print("="*70)

    manager = OllamaManager(warmup_on_init=False)

    if not manager.available_models:
        print("No Ollama models available. Install with: ollama pull mistral")
        return

    # Select a model
    model = manager.select_model(TaskType.FAST_ANALYSIS)
    print(f"Using model: {model}\n")

    # Simple test prompt
    prompt = """Return a JSON array with 2 hypotheses about why a database might timeout.

Return ONLY valid JSON in this exact format:
[
  {
    "hypothesis": "First hypothesis",
    "confidence": 0.8
  },
  {
    "hypothesis": "Second hypothesis",
    "confidence": 0.7
  }
]

Do not include any other text, just the JSON array."""

    print("Prompt:")
    print(prompt)
    print("\n" + "="*70)
    print("Raw Response from Ollama:")
    print("="*70)

    try:
        # Call Ollama directly
        response_text, tokens, duration = manager._call_ollama_sync(
            model=model,
            prompt=prompt,
            max_tokens=500,
            temperature=0.3
        )

        print(f"Response ({len(response_text)} chars, {duration:.0f}ms):")
        print("-"*70)
        print(repr(response_text))  # Use repr to see escape characters
        print("-"*70)
        print("\nActual output:")
        print(response_text)
        print("-"*70)

        # Try to parse
        import json
        try:
            parsed = json.loads(response_text)
            print("\n✓ Successfully parsed as JSON!")
            print(f"Type: {type(parsed)}")
            print(f"Content: {json.dumps(parsed, indent=2)}")
        except json.JSONDecodeError as e:
            print(f"\n✗ JSON parse error: {e}")
            print(f"Error at position {e.pos}")
            if e.pos < len(response_text):
                print(f"Character at error: {repr(response_text[e.pos])}")
                print(f"Context: ...{repr(response_text[max(0,e.pos-20):e.pos+20])}...")

    except Exception as e:
        print(f"\n✗ Error calling Ollama: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_ollama_response())
