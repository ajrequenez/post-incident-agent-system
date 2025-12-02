#!/usr/bin/env python3
"""Setup script for Ollama integration.

This script:
1. Checks for Ollama installation
2. Downloads and configures optimal models
3. Installs Python dependencies
4. Tests the installation
5. Provides configuration recommendations
"""

import os
import sys
import subprocess
import platform
import json
from pathlib import Path
from typing import List, Dict, Any, Optional


class Colors:
    """Terminal colors for output."""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def print_header(text: str):
    """Print section header."""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*70}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*70}{Colors.ENDC}\n")


def print_success(text: str):
    """Print success message."""
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")


def print_warning(text: str):
    """Print warning message."""
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")


def print_error(text: str):
    """Print error message."""
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")


def print_info(text: str):
    """Print info message."""
    print(f"{Colors.OKBLUE}ℹ {text}{Colors.ENDC}")


def check_ollama_installed() -> bool:
    """Check if Ollama is installed."""
    try:
        result = subprocess.run(
            ["ollama", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def install_ollama():
    """Provide instructions for installing Ollama."""
    print_header("Install Ollama")

    system = platform.system()

    if system == "Darwin":  # macOS
        print_info("macOS detected. Install Ollama using one of these methods:")
        print("\n1. Download from website:")
        print("   https://ollama.ai/download")
        print("\n2. Using Homebrew:")
        print("   brew install ollama")
    elif system == "Linux":
        print_info("Linux detected. Install Ollama using:")
        print("\ncurl -fsSL https://ollama.ai/install.sh | sh")
    elif system == "Windows":
        print_info("Windows detected. Download from:")
        print("https://ollama.ai/download")
    else:
        print_warning(f"Unknown system: {system}")
        print_info("Visit https://ollama.ai for installation instructions")

    print("\n" + "="*70)
    input("Press Enter after installing Ollama to continue...")


def check_ollama_running() -> bool:
    """Check if Ollama service is running."""
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def start_ollama():
    """Start Ollama service."""
    print_info("Starting Ollama service...")

    system = platform.system()

    if system == "Darwin":  # macOS
        print_info("On macOS, Ollama runs automatically when you pull a model")
        print_info("You can also start it manually with: ollama serve")
    elif system == "Linux":
        print_info("Starting Ollama service...")
        try:
            subprocess.Popen(
                ["ollama", "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            print_success("Ollama service started")
        except Exception as e:
            print_warning(f"Could not start Ollama service: {e}")
            print_info("Start it manually with: ollama serve")
    else:
        print_info("Start Ollama service manually: ollama serve")


def get_system_memory_gb() -> Optional[float]:
    """Get available system memory in GB."""
    try:
        if platform.system() == "Darwin":
            result = subprocess.run(
                ["sysctl", "-n", "hw.memsize"],
                capture_output=True,
                text=True
            )
            bytes_memory = int(result.stdout.strip())
            return bytes_memory / (1024**3)
        elif platform.system() == "Linux":
            with open("/proc/meminfo") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        return kb / (1024**2)
        return None
    except Exception:
        return None


def recommend_models() -> List[Dict[str, Any]]:
    """Recommend models based on system capabilities."""
    memory_gb = get_system_memory_gb()

    if memory_gb is None:
        print_warning("Could not detect system memory, recommending conservative models")
        memory_gb = 8.0

    print_info(f"Detected system memory: {memory_gb:.1f} GB")

    models = []

    # Essential models (always recommend)
    models.append({
        'name': 'mistral',
        'priority': 'essential',
        'reason': 'Fast general-purpose model (5GB)',
        'size_gb': 5.0
    })

    # Recommended based on memory
    if memory_gb >= 8:
        models.append({
            'name': 'llama2',
            'priority': 'recommended',
            'reason': 'Solid reasoning capabilities (4GB)',
            'size_gb': 4.0
        })

    if memory_gb >= 12:
        models.append({
            'name': 'codellama',
            'priority': 'recommended',
            'reason': 'Code and log analysis (5GB)',
            'size_gb': 5.0
        })

    if memory_gb >= 16:
        models.append({
            'name': 'llama2:13b',
            'priority': 'optional',
            'reason': 'Higher quality reasoning (9GB)',
            'size_gb': 9.0
        })

    if memory_gb >= 32:
        models.append({
            'name': 'mixtral',
            'priority': 'optional',
            'reason': 'Best quality for complex analysis (26GB)',
            'size_gb': 26.0
        })

    # Lightweight option
    models.append({
        'name': 'phi',
        'priority': 'optional',
        'reason': 'Lightweight for quick analysis (2GB)',
        'size_gb': 2.0
    })

    return models


def pull_model(model_name: str) -> bool:
    """Pull an Ollama model."""
    print_info(f"Pulling model: {model_name}")
    print_info("This may take several minutes depending on model size...")

    try:
        result = subprocess.run(
            ["ollama", "pull", model_name],
            timeout=600  # 10 minute timeout
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print_error(f"Timeout pulling model: {model_name}")
        return False
    except Exception as e:
        print_error(f"Error pulling model {model_name}: {e}")
        return False


def list_installed_models() -> List[str]:
    """List currently installed Ollama models."""
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')[1:]  # Skip header
            models = []
            for line in lines:
                if line.strip():
                    parts = line.split()
                    if parts:
                        models.append(parts[0])
            return models
        return []
    except Exception:
        return []


def setup_models(interactive: bool = True):
    """Setup Ollama models."""
    print_header("Setup Ollama Models")

    # Get recommendations
    recommended = recommend_models()

    # Check what's already installed
    installed = list_installed_models()
    print_info(f"Currently installed models: {', '.join(installed) if installed else 'none'}")

    # Show recommendations
    print("\nRecommended models:")
    for i, model in enumerate(recommended, 1):
        status = "✓ Installed" if model['name'] in installed else "  Not installed"
        print(f"{i}. {model['name']:20s} [{model['priority']:12s}] {status}")
        print(f"   {model['reason']}")

    if not interactive:
        # Auto-install essential models
        print_info("\nAuto-installing essential models...")
        for model in recommended:
            if model['priority'] == 'essential' and model['name'] not in installed:
                if pull_model(model['name']):
                    print_success(f"Installed: {model['name']}")
                else:
                    print_error(f"Failed to install: {model['name']}")
        return

    # Interactive selection
    print("\nOptions:")
    print("  a - Install all recommended models")
    print("  e - Install essential models only")
    print("  c - Custom selection")
    print("  s - Skip model installation")

    choice = input("\nYour choice [e]: ").strip().lower() or 'e'

    models_to_install = []

    if choice == 'a':
        models_to_install = [m['name'] for m in recommended if m['name'] not in installed]
    elif choice == 'e':
        models_to_install = [m['name'] for m in recommended
                           if m['priority'] == 'essential' and m['name'] not in installed]
    elif choice == 'c':
        print("\nSelect models to install (comma-separated numbers):")
        selection = input("Numbers: ").strip()
        indices = [int(x.strip()) - 1 for x in selection.split(',') if x.strip().isdigit()]
        models_to_install = [recommended[i]['name'] for i in indices
                           if 0 <= i < len(recommended) and recommended[i]['name'] not in installed]
    elif choice == 's':
        print_info("Skipping model installation")
        return
    else:
        print_warning("Invalid choice, installing essential models")
        models_to_install = [m['name'] for m in recommended
                           if m['priority'] == 'essential' and m['name'] not in installed]

    # Install selected models
    if models_to_install:
        print(f"\nInstalling {len(models_to_install)} model(s)...")
        for model_name in models_to_install:
            if pull_model(model_name):
                print_success(f"Installed: {model_name}")
            else:
                print_error(f"Failed to install: {model_name}")
    else:
        print_info("No new models to install")


def install_python_dependencies():
    """Install Python dependencies."""
    print_header("Install Python Dependencies")

    dependencies = [
        ("sentence-transformers", "Offline embeddings (required)"),
        ("torch", "PyTorch for embeddings (required)"),
        ("numpy", "Numerical operations (required)"),
    ]

    print("The following Python packages are required:")
    for pkg, desc in dependencies:
        print(f"  - {pkg:25s} {desc}")

    print("\nInstallation command:")
    print("  pip install sentence-transformers torch numpy")

    choice = input("\nInstall now? [Y/n]: ").strip().lower()
    if choice in ['', 'y', 'yes']:
        try:
            print_info("Installing dependencies...")
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "sentence-transformers", "torch", "numpy"],
                check=True
            )
            print_success("Dependencies installed successfully")
        except subprocess.CalledProcessError:
            print_error("Failed to install dependencies")
            print_info("Install manually with: pip install sentence-transformers torch numpy")
    else:
        print_info("Skipping dependency installation")


def test_installation():
    """Test the Ollama integration."""
    print_header("Test Installation")

    # Test Ollama
    print_info("Testing Ollama connection...")
    if check_ollama_running():
        print_success("Ollama is running")
    else:
        print_error("Ollama is not running")
        print_info("Start it with: ollama serve")
        return False

    # List models
    installed = list_installed_models()
    if installed:
        print_success(f"Found {len(installed)} installed model(s)")
        for model in installed:
            print(f"  - {model}")
    else:
        print_warning("No models installed")
        print_info("Install models with this script or: ollama pull mistral")

    # Test Python imports
    print_info("\nTesting Python dependencies...")
    missing = []

    try:
        import sentence_transformers
        print_success("sentence-transformers available")
    except ImportError:
        print_error("sentence-transformers not available")
        missing.append("sentence-transformers")

    try:
        import torch
        print_success("torch available")
    except ImportError:
        print_error("torch not available")
        missing.append("torch")

    try:
        import numpy
        print_success("numpy available")
    except ImportError:
        print_error("numpy not available")
        missing.append("numpy")

    if missing:
        print_warning(f"\nMissing dependencies: {', '.join(missing)}")
        print_info(f"Install with: pip install {' '.join(missing)}")
        return False

    # Test integration
    print_info("\nTesting Ollama integration...")
    try:
        from reasoning.ollama_manager import OllamaManager

        manager = OllamaManager(warmup_on_init=False)
        if manager.available_models:
            print_success(f"OllamaManager initialized with {len(manager.available_models)} models")
            print_info("Available models: " + ", ".join(manager.available_models))
        else:
            print_warning("OllamaManager initialized but no models available")
            return False

    except Exception as e:
        print_error(f"Failed to initialize OllamaManager: {e}")
        return False

    print_success("\n✓ Installation test passed!")
    return True


def create_config_file():
    """Create example configuration file."""
    print_header("Create Configuration File")

    config = {
        "ollama": {
            "enabled": True,
            "prefer_offline": True,
            "cache_dir": ".ollama_cache",
            "enable_gpu": True,
            "warmup_on_init": True,
            "max_cache_size_mb": 1000,
            "confidence_threshold": 0.6
        },
        "embeddings": {
            "model_name": "all-MiniLM-L6-v2",
            "cache_dir": ".embeddings_cache",
            "use_gpu": True
        },
        "fallback_chain": [
            "ollama",
            "claude",
            "rules"
        ]
    }

    config_path = Path("ollama_config.json")

    if config_path.exists():
        print_warning(f"Config file already exists: {config_path}")
        choice = input("Overwrite? [y/N]: ").strip().lower()
        if choice not in ['y', 'yes']:
            print_info("Keeping existing config")
            return

    try:
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        print_success(f"Created config file: {config_path}")
        print_info("Edit this file to customize settings")
    except Exception as e:
        print_error(f"Failed to create config: {e}")


def main():
    """Main setup function."""
    print(f"{Colors.BOLD}{Colors.OKCYAN}")
    print("="*70)
    print(" Ollama Integration Setup for Post-Incident Intelligence")
    print("="*70)
    print(f"{Colors.ENDC}")

    # Parse arguments
    interactive = '--non-interactive' not in sys.argv

    # Check Ollama installation
    print_header("Step 1: Check Ollama Installation")

    if not check_ollama_installed():
        print_error("Ollama is not installed")
        if interactive:
            install_ollama()
            # Recheck
            if not check_ollama_installed():
                print_error("Ollama installation failed")
                sys.exit(1)
        else:
            print_info("Install Ollama from: https://ollama.ai")
            sys.exit(1)

    print_success("Ollama is installed")

    # Check if Ollama is running
    if not check_ollama_running():
        print_warning("Ollama service is not running")
        if interactive:
            start_ollama()
            import time
            time.sleep(2)  # Wait for service to start

    # Setup models
    setup_models(interactive=interactive)

    # Install Python dependencies
    if interactive:
        install_python_dependencies()
    else:
        print_info("Install Python dependencies with: pip install sentence-transformers torch numpy")

    # Test installation
    success = test_installation()

    # Create config
    if interactive and success:
        create_config_file()

    # Summary
    print_header("Setup Complete")

    if success:
        print_success("Ollama integration is ready to use!")
        print("\nNext steps:")
        print("  1. Run the system with: python3 main.py --incident-file examples/sample_incident_database.json --use-ollama")
        print("  2. Or use hybrid mode: python3 main.py --incident-file examples/sample_incident_database.json --use-llm --prefer-offline")
        print("\nDocumentation:")
        print("  - Ollama: https://ollama.ai")
        print("  - sentence-transformers: https://www.sbert.net/")
    else:
        print_warning("Setup completed with some issues")
        print_info("Review the errors above and fix them before using the system")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Setup interrupted by user{Colors.ENDC}")
        sys.exit(1)
    except Exception as e:
        print_error(f"Setup failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
