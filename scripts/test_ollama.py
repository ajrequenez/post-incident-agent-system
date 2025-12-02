#!/usr/bin/env python3
"""Test script for Ollama integration."""

import asyncio
import json
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reasoning import (
    OllamaManager,
    TaskType,
    HybridAnalyzer,
    OfflineEmbeddings,
    AnalysisBackend
)


async def test_ollama_manager():
    """Test OllamaManager basic functionality."""
    print("\n" + "="*70)
    print("Testing OllamaManager")
    print("="*70)

    try:
        manager = OllamaManager(
            cache_dir=".test_ollama_cache",
            warmup_on_init=False  # Skip warmup for faster testing
        )

        # Check available models
        print(f"\nAvailable models: {manager.available_models}")
        print(f"GPU available: {manager.gpu_available}")

        if not manager.available_models:
            print("\n⚠ No Ollama models installed. Run: ollama pull mistral")
            return False

        # Test model selection
        model = manager.select_model(TaskType.ROOT_CAUSE)
        print(f"\nSelected model for root cause: {model}")

        # Test simple generation
        print("\nTesting simple generation...")
        prompt = "What is 2+2? Answer in one sentence."

        response = await manager.generate(
            prompt=prompt,
            task_type=TaskType.FAST_ANALYSIS,
            max_tokens=50
        )

        print(f"\nResponse from {response.model}:")
        print(f"Content: {response.content[:200]}...")
        print(f"Confidence: {response.confidence:.2f}")
        print(f"Cached: {response.cached}")
        print(f"Duration: {response.duration_ms:.0f}ms")

        # Test caching
        print("\nTesting cache (same prompt again)...")
        response2 = await manager.generate(
            prompt=prompt,
            task_type=TaskType.FAST_ANALYSIS,
            max_tokens=50
        )
        print(f"Cached: {response2.cached} (should be True)")

        # Get stats
        stats = manager.get_stats()
        print(f"\nStats:")
        print(f"  API calls: {stats['api_calls']}")
        print(f"  Cache hits: {stats['cache_hits']}")
        print(f"  Cache hit rate: {stats['cache_hit_rate']:.2%}")

        print("\n✓ OllamaManager test passed")
        return True

    except Exception as e:
        print(f"\n✗ OllamaManager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_hybrid_analyzer():
    """Test HybridAnalyzer with fallback."""
    print("\n" + "="*70)
    print("Testing HybridAnalyzer")
    print("="*70)

    try:
        analyzer = HybridAnalyzer(
            prefer_offline=True,
            enable_claude=True,
            enable_ollama=True
        )

        # Mock evidence
        evidence = {
            'logs': [
                {'timestamp': '2024-01-01T10:00:00Z', 'level': 'ERROR', 'message': 'Database connection timeout'},
                {'timestamp': '2024-01-01T10:01:00Z', 'level': 'ERROR', 'message': 'Connection pool exhausted'}
            ],
            'metric_anomalies': [
                {'metric': 'db.connections', 'value': 95, 'z_score': 4.5, 'severity': 'high'}
            ],
            'alerts': [
                {'timestamp': '2024-01-01T10:00:00Z', 'severity': 'critical', 'message': 'High error rate'}
            ]
        }

        print("\nAnalyzing root cause with fallback chain...")
        result = await analyzer.analyze_root_cause(evidence)

        print(f"\nBackend used: {result['_metadata']['backend']}")
        print(f"Number of hypotheses: {len(result.get('hypotheses', []))}")

        if result.get('hypotheses'):
            print(f"\nTop hypothesis:")
            hyp = result['hypotheses'][0]
            print(f"  Hypothesis: {hyp.get('hypothesis', 'N/A')}")
            print(f"  Confidence: {hyp.get('confidence', 0):.2f}")

        # Get stats
        stats = analyzer.get_stats()
        print(f"\nFallback chain: {' → '.join(stats['fallback_chain'])}")

        print("\n✓ HybridAnalyzer test passed")
        return True

    except Exception as e:
        print(f"\n✗ HybridAnalyzer test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_offline_embeddings():
    """Test OfflineEmbeddings."""
    print("\n" + "="*70)
    print("Testing OfflineEmbeddings")
    print("="*70)

    try:
        embeddings = OfflineEmbeddings(
            model_name="all-MiniLM-L6-v2",
            cache_dir=".test_embeddings_cache",
            use_gpu=True
        )

        # Test embedding generation
        print("\nGenerating embeddings...")
        text1 = "Database connection timeout"
        text2 = "Database connection pool exhausted"
        text3 = "Memory leak in application"

        emb1 = embeddings.generate_embedding(text1)
        emb2 = embeddings.generate_embedding(text2)
        emb3 = embeddings.generate_embedding(text3)

        if emb1:
            print(f"Embedding dimension: {len(emb1)}")

            # Calculate similarities
            sim_12 = embeddings._cosine_similarity(emb1, emb2)
            sim_13 = embeddings._cosine_similarity(emb1, emb3)

            print(f"\nSimilarity scores:")
            print(f"  '{text1}' vs '{text2}': {sim_12:.3f}")
            print(f"  '{text1}' vs '{text3}': {sim_13:.3f}")
            print(f"  (Higher score = more similar)")

            # Test similarity search
            print("\nTesting similarity search...")
            candidates = [
                {'incident_id': 'INC-001', 'text': 'Database timeout issue'},
                {'incident_id': 'INC-002', 'text': 'Memory exhaustion'},
                {'incident_id': 'INC-003', 'text': 'Connection pool problem'},
            ]

            similar = embeddings.find_similar(
                query_text="Database connection error",
                candidates=candidates,
                top_k=2
            )

            print(f"\nTop similar incidents:")
            for result in similar:
                print(f"  {result.incident_id}: {result.score:.3f}")

            # Get stats
            stats = embeddings.get_stats()
            print(f"\nEmbedding stats:")
            print(f"  Model: {stats['model_name']}")
            print(f"  Dimension: {stats['dimension']}")
            print(f"  Cached embeddings: {stats['cached_embeddings']}")

            print("\n✓ OfflineEmbeddings test passed")
            return True
        else:
            print("\n⚠ Embeddings not available (sentence-transformers not installed)")
            print("Install with: pip install sentence-transformers")
            return False

    except Exception as e:
        print(f"\n✗ OfflineEmbeddings test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_batch_processing():
    """Test batch processing."""
    print("\n" + "="*70)
    print("Testing Batch Processing")
    print("="*70)

    try:
        manager = OllamaManager(
            cache_dir=".test_ollama_cache",
            warmup_on_init=False
        )

        if not manager.available_models:
            print("\n⚠ No models available for batch test")
            return False

        # Test batch generation
        prompts = [
            "What is 1+1?",
            "What is 2+2?",
            "What is 3+3?",
        ]

        print(f"\nProcessing {len(prompts)} prompts in batch...")
        import time
        start = time.time()

        responses = await manager.batch_generate(
            prompts=prompts,
            task_type=TaskType.FAST_ANALYSIS,
            max_concurrent=2  # Process 2 at a time
        )

        duration = time.time() - start

        print(f"Completed in {duration:.1f}s")
        print(f"Average: {duration/len(prompts):.1f}s per prompt")

        for i, response in enumerate(responses):
            print(f"\nPrompt {i+1}: {response.content[:50]}...")

        print("\n✓ Batch processing test passed")
        return True

    except Exception as e:
        print(f"\n✗ Batch processing test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests."""
    print("\n" + "="*70)
    print(" Ollama Integration Test Suite")
    print("="*70)

    results = {}

    # Test OllamaManager
    results['ollama_manager'] = await test_ollama_manager()

    # Test HybridAnalyzer
    results['hybrid_analyzer'] = await test_hybrid_analyzer()

    # Test OfflineEmbeddings
    results['offline_embeddings'] = await test_offline_embeddings()

    # Test Batch Processing
    results['batch_processing'] = await test_batch_processing()

    # Summary
    print("\n" + "="*70)
    print(" Test Summary")
    print("="*70)

    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{test_name:25s}: {status}")

    total_tests = len(results)
    passed_tests = sum(results.values())

    print(f"\nTotal: {passed_tests}/{total_tests} tests passed")

    if passed_tests == total_tests:
        print("\n✓ All tests passed!")
        return 0
    else:
        print(f"\n⚠ {total_tests - passed_tests} test(s) failed")
        return 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nFatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
