# Ollama Integration - Quick Start Guide

## Installation (5 minutes)

### 1. Install Ollama

```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.ai/install.sh | sh

# Windows
# Download from https://ollama.ai/download
```

### 2. Run Setup Script

```bash
# Automated setup (recommended)
python3 scripts/setup_ollama.py

# This will:
# - Check Ollama installation
# - Recommend models based on your system
# - Download models
# - Install Python dependencies
# - Test the integration
```

### 3. Alternative: Manual Setup

```bash
# Pull essential model
ollama pull mistral

# Install Python dependencies
pip install sentence-transformers torch numpy

# Test installation
python3 scripts/test_ollama.py
```

## Usage Examples

### Basic Usage

```python
import asyncio
from reasoning import OllamaManager, TaskType

async def analyze():
    # Initialize
    manager = OllamaManager()

    # Generate analysis
    response = await manager.generate(
        prompt="Analyze this database timeout incident...",
        task_type=TaskType.ROOT_CAUSE
    )

    print(response.content)

asyncio.run(analyze())
```

### Hybrid Mode (Recommended)

```python
from reasoning import HybridAnalyzer

# Initialize with fallback chain
analyzer = HybridAnalyzer(
    prefer_offline=True,  # Try Ollama first
    enable_claude=True,   # Fallback to Claude
    enable_ollama=True
)

# Automatic fallback if Ollama fails
result = await analyzer.analyze_root_cause(evidence)
print(f"Backend used: {result['_metadata']['backend']}")
```

### Offline Similarity Search

```python
from reasoning import OfflineEmbeddings

embeddings = OfflineEmbeddings()

# Find similar incidents
similar = embeddings.find_similar(
    query_text="Database connection timeout",
    candidates=historical_incidents,
    top_k=5
)

for result in similar:
    print(f"{result.incident_id}: {result.score:.2f}")
```

## Command Line

```bash
# Use Ollama exclusively
python3 main.py --incident-file sample.json --use-ollama

# Hybrid mode (prefer offline)
python3 main.py --incident-file sample.json --use-llm --prefer-offline

# With specific model
python3 main.py --incident-file sample.json --use-ollama --model mixtral
```

## Model Selection Guide

### System Requirements

| Available RAM | Recommended Models |
|---------------|-------------------|
| 8 GB | mistral, llama2, phi |
| 16 GB | + codellama, llama2:13b |
| 32 GB+ | + mixtral |

### Task-Specific Models

| Task | Best Model | Alternative |
|------|-----------|-------------|
| Quick analysis | mistral | phi |
| Root cause | mixtral | llama2:13b |
| Code/logs | codellama | mixtral |
| General | llama2 | mistral |

### Install Models

```bash
# Essential (5 GB)
ollama pull mistral

# Recommended (4 GB)
ollama pull llama2

# For code analysis (5.5 GB)
ollama pull codellama

# High quality (9 GB)
ollama pull llama2:13b

# Best quality (26 GB)
ollama pull mixtral

# Lightweight (2 GB)
ollama pull phi
```

## Performance Tips

1. **Enable GPU**: 10-50x faster
   ```python
   manager = OllamaManager(enable_gpu=True)
   ```

2. **Warm up models**: Reduces first-request latency
   ```python
   manager = OllamaManager(warmup_on_init=True)
   ```

3. **Use caching**: Massive speed improvement
   ```python
   # Caching enabled by default
   response = await manager.generate(..., use_cache=True)
   ```

4. **Batch processing**: More efficient
   ```python
   responses = await manager.batch_generate(
       prompts=[...],
       max_concurrent=3
   )
   ```

5. **Choose right model**: Don't use mixtral for simple tasks

## Troubleshooting

### Ollama not running

```bash
# Start Ollama service
ollama serve
```

### No models installed

```bash
# List models
ollama list

# Pull model
ollama pull mistral
```

### Import errors

```bash
# Install dependencies
pip install -r requirements-ollama.txt
```

### Slow performance

- Use faster model (mistral, phi)
- Enable GPU
- Warm up models
- Enable caching
- Reduce batch size

### Out of memory

- Use smaller model
- Close other applications
- Check system requirements

## Verification

```bash
# Run test suite
python3 scripts/test_ollama.py

# Should see:
# ✓ OllamaManager test passed
# ✓ HybridAnalyzer test passed
# ✓ OfflineEmbeddings test passed
# ✓ Batch processing test passed
```

## Next Steps

1. Read [OLLAMA_INTEGRATION.md](OLLAMA_INTEGRATION.md) for detailed documentation
2. Try example: `python3 main.py --incident-file examples/sample_incident_database.json --use-ollama`
3. Explore model-specific prompts in `reasoning/ollama_prompts.py`
4. Customize configuration in `ollama_config.json`

## Resources

- **Ollama**: https://ollama.ai
- **Models**: https://ollama.ai/library
- **sentence-transformers**: https://www.sbert.net/

## Support

- Issues? Check [OLLAMA_INTEGRATION.md](OLLAMA_INTEGRATION.md) troubleshooting section
- Run setup script: `python3 scripts/setup_ollama.py`
- Test installation: `python3 scripts/test_ollama.py`
- Check Ollama: `ollama list` and `ollama run mistral "hello"`
