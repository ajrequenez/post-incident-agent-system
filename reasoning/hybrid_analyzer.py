"""Hybrid LLM analyzer with intelligent fallback chain.

Implements the fallback strategy: LLM -> Ollama -> GPT -> Rules
Combines multiple LLM backends with offline operation support.
"""

import os
import asyncio
import logging
from typing import Dict, List, Any, Optional
from enum import Enum

from .llm_analyzer import LLMAnalyzer
from .ollama_manager import OllamaManager, TaskType, ModelResponse
from .ollama_prompts import OllamaPrompts

# Conditional import for numpy-dependent module
try:
    from .offline_embeddings import OfflineEmbeddings
    _HAS_OFFLINE_EMBEDDINGS = True
except ImportError:
    OfflineEmbeddings = None
    _HAS_OFFLINE_EMBEDDINGS = False

logger = logging.getLogger(__name__)


class AnalysisBackend(Enum):
    """Available analysis backends."""
    CLAUDE = "claude"
    OLLAMA = "ollama"
    OPENAI = "openai"
    RULES = "rules"


class HybridAnalyzer:
    """Hybrid LLM analyzer with intelligent fallback.

    Features:
    - Multi-backend support (Claude, Ollama, OpenAI, Rules)
    - Automatic fallback chain
    - Offline operation support
    - Semantic similarity search
    - Performance tracking
    - Cost optimization
    """

    def __init__(
        self,
        prefer_offline: bool = True,
        enable_claude: bool = True,
        enable_ollama: bool = True,
        enable_openai: bool = False,
        ollama_cache_dir: str = ".ollama_cache",
        claude_cache_dir: str = ".llm_cache",
        embeddings_cache_dir: str = ".embeddings_cache"
    ):
        """Initialize hybrid analyzer.

        Args:
            prefer_offline: Prefer offline backends (Ollama) over API calls
            enable_claude: Enable Claude API
            enable_ollama: Enable Ollama
            enable_openai: Enable OpenAI API
            ollama_cache_dir: Cache directory for Ollama
            claude_cache_dir: Cache directory for Claude
            embeddings_cache_dir: Cache directory for embeddings
        """
        self.prefer_offline = prefer_offline

        # Initialize backends
        self.backends: Dict[AnalysisBackend, Any] = {}

        # Ollama (offline)
        if enable_ollama:
            try:
                self.backends[AnalysisBackend.OLLAMA] = OllamaManager(
                    cache_dir=ollama_cache_dir,
                    enable_gpu=True,
                    warmup_on_init=True
                )
                logger.info("Ollama backend initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Ollama: {e}")

        # Claude (API)
        if enable_claude:
            try:
                self.backends[AnalysisBackend.CLAUDE] = LLMAnalyzer(
                    cache_dir=claude_cache_dir
                )
                logger.info("Claude backend initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Claude: {e}")

        # OpenAI (API) - placeholder for future implementation
        if enable_openai:
            logger.info("OpenAI backend not yet implemented")

        # Offline embeddings for similarity search (requires numpy)
        if _HAS_OFFLINE_EMBEDDINGS and OfflineEmbeddings is not None:
            self.embeddings = OfflineEmbeddings(
                cache_dir=embeddings_cache_dir,
                use_gpu=True
            )
        else:
            self.embeddings = None
            logger.warning("Offline embeddings not available (numpy not installed)")

        # Performance tracking
        self.backend_stats: Dict[AnalysisBackend, Dict[str, Any]] = {
            backend: {
                'calls': 0,
                'successes': 0,
                'failures': 0,
                'total_duration_ms': 0.0,
                'cache_hits': 0
            }
            for backend in AnalysisBackend
        }

        logger.info(f"HybridAnalyzer initialized with {len(self.backends)} backends")

    def _get_fallback_chain(self) -> List[AnalysisBackend]:
        """Get ordered list of backends to try.

        Returns:
            List of backends in priority order
        """
        if self.prefer_offline:
            # Prefer offline first
            chain = []
            if AnalysisBackend.OLLAMA in self.backends:
                chain.append(AnalysisBackend.OLLAMA)
            if AnalysisBackend.CLAUDE in self.backends:
                chain.append(AnalysisBackend.CLAUDE)
            if AnalysisBackend.OPENAI in self.backends:
                chain.append(AnalysisBackend.OPENAI)
            chain.append(AnalysisBackend.RULES)  # Always fallback to rules
            return chain
        else:
            # Prefer API first
            chain = []
            if AnalysisBackend.CLAUDE in self.backends:
                chain.append(AnalysisBackend.CLAUDE)
            if AnalysisBackend.OPENAI in self.backends:
                chain.append(AnalysisBackend.OPENAI)
            if AnalysisBackend.OLLAMA in self.backends:
                chain.append(AnalysisBackend.OLLAMA)
            chain.append(AnalysisBackend.RULES)
            return chain

    async def analyze_root_cause(
        self,
        evidence: Dict[str, Any],
        prefer_backend: Optional[AnalysisBackend] = None
    ) -> Dict[str, Any]:
        """Generate root cause hypotheses with fallback.

        Args:
            evidence: Evidence dictionary
            prefer_backend: Optional preferred backend

        Returns:
            Analysis results with metadata
        """
        # Determine backend order
        if prefer_backend and prefer_backend in self.backends:
            chain = [prefer_backend] + [b for b in self._get_fallback_chain() if b != prefer_backend]
        else:
            chain = self._get_fallback_chain()

        errors = []

        for backend in chain:
            try:
                logger.debug(f"Trying root cause analysis with: {backend.value}")

                if backend == AnalysisBackend.OLLAMA:
                    result = await self._analyze_root_cause_ollama(evidence)
                elif backend == AnalysisBackend.CLAUDE:
                    result = await self._analyze_root_cause_claude(evidence)
                elif backend == AnalysisBackend.RULES:
                    result = self._analyze_root_cause_rules(evidence)
                else:
                    continue

                # Track success
                self.backend_stats[backend]['calls'] += 1
                self.backend_stats[backend]['successes'] += 1

                # Add metadata
                result['_metadata'] = {
                    'backend': backend.value,
                    'fallback_chain': [b.value for b in chain],
                    'errors': errors
                }

                return result

            except Exception as e:
                logger.warning(f"Backend {backend.value} failed: {e}")
                self.backend_stats[backend]['calls'] += 1
                self.backend_stats[backend]['failures'] += 1
                errors.append(f"{backend.value}: {str(e)}")
                continue

        # All backends failed
        raise Exception(f"All backends failed for root cause analysis. Errors: {'; '.join(errors)}")

    async def _analyze_root_cause_ollama(self, evidence: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze root cause using Ollama."""
        ollama: OllamaManager = self.backends[AnalysisBackend.OLLAMA]

        # Prepare prompt data
        evidence_summary = self._format_evidence_summary(evidence)
        logs_sample = self._format_logs_sample(evidence.get('logs', []))
        anomalies = self._format_anomalies(evidence.get('metric_anomalies', []))
        alerts = self._format_alerts(evidence.get('alerts', []))

        # Select model for root cause analysis
        model = ollama.select_model(TaskType.ROOT_CAUSE)

        if model is None:
            raise Exception("No suitable Ollama model available")

        # Get model-specific prompt
        prompt = OllamaPrompts.get_prompt(
            model_name=model,
            prompt_type="root_cause",
            evidence_summary=evidence_summary,
            logs_sample=logs_sample,
            anomalies=anomalies,
            alerts=alerts
        )

        # Generate response
        response = await ollama.generate(
            prompt=prompt,
            task_type=TaskType.ROOT_CAUSE,
            model=model,
            max_tokens=2000
        )

        # Parse JSON response
        try:
            result = self._parse_json_response(response.content)
            hypotheses = self._unwrap_ollama_response(result)

            # Ensure hypotheses is a list
            if not isinstance(hypotheses, list):
                logger.warning(f"Expected list of hypotheses, got {type(hypotheses)}")
                hypotheses = []

            return {
                'hypotheses': hypotheses,
                'model': response.model,
                'confidence': response.confidence,
                'cached': response.cached
            }
        except Exception as e:
            logger.error(f"Failed to parse Ollama response: {e}")
            logger.debug(f"Response content: {response.content[:500]}")
            raise

    async def _analyze_root_cause_claude(self, evidence: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze root cause using Claude."""
        claude: LLMAnalyzer = self.backends[AnalysisBackend.CLAUDE]

        # Use existing LLM analyzer
        hypotheses = claude.analyze_root_cause(evidence)

        return {
            'hypotheses': hypotheses,
            'model': 'claude-sonnet-4-20250514',
            'confidence': 0.9,
            'cached': False
        }

    def _analyze_root_cause_rules(self, evidence: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze root cause using rule-based heuristics."""
        # Simple rule-based analysis as final fallback
        hypotheses = []

        # Check for common patterns
        anomalies = evidence.get('metric_anomalies', [])
        logs = evidence.get('logs', [])
        alerts = evidence.get('alerts', [])

        # Database issues
        db_keywords = ['database', 'connection', 'pool', 'query', 'timeout']
        if any(any(kw in str(a).lower() for kw in db_keywords) for a in anomalies + logs + alerts):
            hypotheses.append({
                'hypothesis': 'Database connection or performance issue',
                'supporting_evidence': ['Database-related keywords found in logs/metrics'],
                'contradicting_evidence': [],
                'confidence': 0.6,
                'reasoning': 'Rule-based detection of database-related patterns'
            })

        # Memory issues
        memory_keywords = ['memory', 'heap', 'oom', 'out of memory']
        if any(any(kw in str(a).lower() for kw in memory_keywords) for a in anomalies + logs + alerts):
            hypotheses.append({
                'hypothesis': 'Memory exhaustion or leak',
                'supporting_evidence': ['Memory-related keywords found in logs/metrics'],
                'contradicting_evidence': [],
                'confidence': 0.6,
                'reasoning': 'Rule-based detection of memory-related patterns'
            })

        # High error rate
        error_anomalies = [a for a in anomalies if 'error' in str(a.get('metric', '')).lower()]
        if len(error_anomalies) > 0:
            hypotheses.append({
                'hypothesis': 'Service degradation causing increased errors',
                'supporting_evidence': [f'{len(error_anomalies)} error-related metric anomalies'],
                'contradicting_evidence': [],
                'confidence': 0.5,
                'reasoning': 'Rule-based detection of elevated error rates'
            })

        if not hypotheses:
            # Generic fallback
            hypotheses.append({
                'hypothesis': 'Service degradation or resource exhaustion',
                'supporting_evidence': [f'{len(anomalies)} metric anomalies detected'],
                'contradicting_evidence': [],
                'confidence': 0.4,
                'reasoning': 'Generic fallback hypothesis based on anomaly count'
            })

        return {
            'hypotheses': hypotheses,
            'model': 'rules-based',
            'confidence': 0.5,
            'cached': False
        }

    async def find_correlations(
        self,
        events: List[Dict[str, Any]],
        deployments: List[Dict[str, Any]] = None,
        metrics_summary: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Find correlations with fallback."""
        chain = self._get_fallback_chain()

        for backend in chain:
            try:
                if backend == AnalysisBackend.OLLAMA:
                    result = await self._find_correlations_ollama(events, deployments, metrics_summary)
                elif backend == AnalysisBackend.CLAUDE:
                    result = await self._find_correlations_claude(events, deployments, metrics_summary)
                elif backend == AnalysisBackend.RULES:
                    result = self._find_correlations_rules(events)
                else:
                    continue

                result['_metadata'] = {'backend': backend.value}
                return result

            except Exception as e:
                logger.warning(f"Backend {backend.value} failed for correlations: {e}")
                continue

        raise Exception("All backends failed for correlation analysis")

    async def _find_correlations_ollama(
        self,
        events: List[Dict[str, Any]],
        deployments: List[Dict[str, Any]],
        metrics_summary: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Find correlations using Ollama."""
        ollama: OllamaManager = self.backends[AnalysisBackend.OLLAMA]

        model = ollama.select_model(TaskType.CORRELATION)
        if model is None:
            raise Exception("No suitable Ollama model available")

        # Format data
        import json
        events_str = self._format_events(events)
        deployments_str = self._format_deployments(deployments or [])
        metrics_str = json.dumps(metrics_summary or {}, indent=2)

        # Get prompt
        prompt = OllamaPrompts.get_prompt(
            model_name=model,
            prompt_type="correlation",
            events=events_str,
            deployments=deployments_str,
            metrics_summary=metrics_str
        )

        # Generate
        response = await ollama.generate(
            prompt=prompt,
            task_type=TaskType.CORRELATION,
            model=model,
            max_tokens=2000
        )

        # Parse
        result = self._parse_json_response(response.content)
        correlations = self._unwrap_ollama_response(result)
        return correlations

    async def _find_correlations_claude(
        self,
        events: List[Dict[str, Any]],
        deployments: List[Dict[str, Any]],
        metrics_summary: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Find correlations using Claude."""
        claude: LLMAnalyzer = self.backends[AnalysisBackend.CLAUDE]
        return claude.find_correlations(events, deployments, metrics_summary)

    def _find_correlations_rules(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Find correlations using rules."""
        if not events:
            return {
                'cascade_chain': [],
                'triggering_event': None,
                'correlations': [],
                'unusual_patterns': []
            }

        # Simple time-based correlation
        return {
            'cascade_chain': [{
                'event': events[0].get('description', 'Initial event'),
                'timestamp': events[0].get('timestamp'),
                'caused_by': None
            }],
            'triggering_event': {
                'event': events[0].get('description', 'Initial event'),
                'timestamp': events[0].get('timestamp'),
                'confidence': 0.5,
                'reasoning': 'First event in timeline (rule-based)'
            },
            'correlations': [],
            'unusual_patterns': ['Automatic pattern detection unavailable']
        }

    # Helper methods (reuse from LLMAnalyzer)
    def _format_evidence_summary(self, evidence: Dict[str, Any]) -> str:
        """Format evidence summary."""
        return f"""
Logs: {len(evidence.get('logs', []))} entries
Metrics: {len(evidence.get('metrics', []))} datapoints
Alerts: {len(evidence.get('alerts', []))} alerts
Traces: {len(evidence.get('traces', []))} traces
Slack Messages: {len(evidence.get('slack_messages', []))} messages
Simulated Metrics: {len(evidence.get('simulated_metrics', []))} metrics
Anomalies Detected: {len(evidence.get('metric_anomalies', []))} anomalies
"""

    def _format_logs_sample(self, logs: List[Dict[str, Any]], max_logs: int = 10) -> str:
        """Format logs sample."""
        sample = logs[:max_logs]
        return "\n".join([
            f"[{log.get('timestamp')}] {log.get('level', 'INFO')}: {log.get('message', '')}"
            for log in sample
        ])

    def _format_anomalies(self, anomalies: List[Dict[str, Any]], max_anomalies: int = 10) -> str:
        """Format anomalies."""
        sample = anomalies[:max_anomalies]
        return "\n".join([
            f"- {a.get('metric')}: {a.get('value')} (z-score: {a.get('z_score', 0):.2f}, severity: {a.get('severity')})"
            for a in sample
        ])

    def _format_alerts(self, alerts: List[Dict[str, Any]]) -> str:
        """Format alerts."""
        return "\n".join([
            f"[{alert.get('timestamp')}] {alert.get('severity', 'UNKNOWN')}: {alert.get('message', '')}"
            for alert in alerts
        ])

    def _format_events(self, events: List[Dict[str, Any]]) -> str:
        """Format events."""
        return "\n".join([
            f"{i+1}. [{event.get('timestamp')}] {event.get('type', 'unknown')}: {event.get('description', '')}"
            for i, event in enumerate(events)
        ])

    def _format_deployments(self, deployments: List[Dict[str, Any]]) -> str:
        """Format deployments."""
        if not deployments:
            return "No deployment history available"
        return "\n".join([
            f"[{d.get('timestamp')}] {d.get('service')}: {d.get('version')} - {d.get('status')}"
            for d in deployments
        ])

    def _parse_json_response(self, response: str) -> Any:
        """Parse JSON from response with robust extraction."""
        import json
        import re

        if not response or not response.strip():
            logger.debug("Empty response received")
            return {}

        original_response = response

        # Step 1: Try to extract JSON from markdown code blocks
        if "```json" in response:
            start = response.find("```json") + 7
            end = response.find("```", start)
            if end > start:
                response = response[start:end].strip()
                logger.debug("Extracted JSON from ```json block")
        elif "```" in response:
            start = response.find("```") + 3
            end = response.find("```", start)
            if end > start:
                response = response[start:end].strip()
                logger.debug("Extracted JSON from ``` block")

        # Step 2: Clean up the response
        response = response.strip()

        # Step 3: Try direct JSON parse first
        try:
            result = json.loads(response)
            logger.debug("Successfully parsed JSON directly")
            return result
        except json.JSONDecodeError:
            pass

        # Step 4: Try to find JSON by matching braces/brackets
        # Find first { or [
        start_obj = response.find('{')
        start_arr = response.find('[')

        # Determine which comes first
        if start_obj == -1 and start_arr == -1:
            logger.warning("No JSON object or array found in response")
            logger.debug(f"Response preview: {response[:200]}")
            return {}

        if start_obj != -1 and (start_arr == -1 or start_obj < start_arr):
            # Object comes first, find matching }
            start = start_obj
            depth = 0
            in_string = False
            escape = False

            for i in range(start, len(response)):
                char = response[i]

                if escape:
                    escape = False
                    continue

                if char == '\\':
                    escape = True
                    continue

                if char == '"' and not escape:
                    in_string = not in_string
                    continue

                if not in_string:
                    if char == '{':
                        depth += 1
                    elif char == '}':
                        depth -= 1
                        if depth == 0:
                            # Found matching brace
                            json_str = response[start:i+1]
                            try:
                                result = json.loads(json_str)
                                logger.debug("Successfully extracted and parsed JSON object")
                                return result
                            except json.JSONDecodeError as e:
                                logger.warning(f"Failed to parse extracted JSON object: {str(e)[:100]}")
                                break
        else:
            # Array comes first, find matching ]
            start = start_arr
            depth = 0
            in_string = False
            escape = False

            for i in range(start, len(response)):
                char = response[i]

                if escape:
                    escape = False
                    continue

                if char == '\\':
                    escape = True
                    continue

                if char == '"' and not escape:
                    in_string = not in_string
                    continue

                if not in_string:
                    if char == '[':
                        depth += 1
                    elif char == ']':
                        depth -= 1
                        if depth == 0:
                            # Found matching bracket
                            json_str = response[start:i+1]
                            try:
                                result = json.loads(json_str)
                                logger.debug("Successfully extracted and parsed JSON array")
                                return result
                            except json.JSONDecodeError as e:
                                logger.warning(f"Failed to parse extracted JSON array: {str(e)[:100]}")
                                break

        # Step 5: Last resort - try simple regex
        json_match = re.search(r'(\{[^}]*\}|\[[^\]]*\])', response, re.DOTALL)
        if json_match:
            try:
                result = json.loads(json_match.group(1))
                logger.debug("Successfully parsed JSON using regex fallback")
                return result
            except json.JSONDecodeError:
                pass

        # All parsing attempts failed
        logger.error(f"All JSON parsing attempts failed")
        logger.debug(f"Original response (first 500 chars): {original_response[:500]}")
        return {}

    def _unwrap_ollama_response(self, data: Any) -> Any:
        """Unwrap Ollama's response format.

        Ollama sometimes wraps responses in {"data": ...} even when we don't request it.

        Args:
            data: Parsed JSON data

        Returns:
            Unwrapped data
        """
        # If it's a dict with a single 'data' key, unwrap it
        if isinstance(data, dict) and len(data) == 1 and 'data' in data:
            logger.debug("Unwrapping Ollama 'data' wrapper")
            return data['data']
        return data

    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics."""
        stats = {
            'backends': {},
            'fallback_chain': [b.value for b in self._get_fallback_chain()],
            'prefer_offline': self.prefer_offline
        }

        # Backend stats
        for backend, backend_obj in self.backends.items():
            if backend == AnalysisBackend.OLLAMA:
                stats['backends']['ollama'] = backend_obj.get_stats()
            elif backend == AnalysisBackend.CLAUDE:
                stats['backends']['claude'] = {
                    'available': not backend_obj.use_mock,
                    'model': 'claude-sonnet-4-20250514'
                }

        # Performance stats
        stats['performance'] = self.backend_stats

        # Embeddings stats
        if self.embeddings is not None:
            stats['embeddings'] = self.embeddings.get_stats()
        else:
            stats['embeddings'] = {'available': False}

        return stats
