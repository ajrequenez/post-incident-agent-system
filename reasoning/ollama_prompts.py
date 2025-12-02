"""Model-specific prompt templates optimized for different Ollama models.

Each model has unique strengths, so prompts are tailored accordingly:
- llama2: General reasoning with detailed instruction following
- mistral: Fast, concise analysis with structured output
- codellama: Code and log analysis with technical focus
- mixtral: Complex reasoning with multi-step analysis
- phi-2: Lightweight, focused analysis for quick insights
"""

from typing import Dict
from enum import Enum


class PromptStyle(Enum):
    """Prompt formatting styles for different models."""
    LLAMA2 = "llama2"
    MISTRAL = "mistral"
    CODELLAMA = "codellama"
    MIXTRAL = "mixtral"
    PHI = "phi"


class OllamaPrompts:
    """Model-specific prompt templates for incident analysis."""

    # ============================================================================
    # LLAMA2 Prompts - Detailed instruction following with step-by-step reasoning
    # ============================================================================

    LLAMA2_ROOT_CAUSE = """You are an expert SRE performing detailed incident analysis.

**Task:** Generate 3-5 root cause hypotheses based on the evidence below.

**Instructions:**
1. Analyze the evidence systematically
2. For each hypothesis, provide:
   - Clear root cause statement
   - Supporting evidence from data
   - Contradicting evidence (if any)
   - Confidence score (0.0 to 1.0)
   - Technical reasoning

**Evidence:**
{evidence_summary}

**Logs (sample):**
{logs_sample}

**Metric Anomalies:**
{anomalies}

**Alerts:**
{alerts}

**Output Format (JSON):**
[
  {
    "hypothesis": "Specific technical root cause",
    "supporting_evidence": ["evidence 1", "evidence 2"],
    "contradicting_evidence": ["contradiction 1"],
    "confidence": 0.85,
    "reasoning": "Detailed technical explanation"
  }
]

Focus on technical accuracy and evidence-based reasoning."""

    LLAMA2_FIVE_WHYS = """You are an expert SRE conducting a Five Whys root cause analysis.

**Problem Statement:** {problem}

**Context:**
{context}

**Instructions:**
1. Ask "Why?" five times, going deeper each level
2. Base each answer on the evidence provided
3. Include supporting evidence for each answer
4. Identify the fundamental root cause

**Output Format (JSON):**
{
  "problem_statement": "Initial problem",
  "whys": [
    {
      "question": "Why did X happen?",
      "answer": "Because Y",
      "evidence": ["fact 1", "fact 2"],
      "depth": 1
    }
  ],
  "root_cause": "Fundamental underlying cause",
  "confidence": 0.85
}

Continue until you reach a fundamental cause (typically 5 levels)."""

    # ============================================================================
    # MISTRAL Prompts - Fast, concise analysis with structured output
    # ============================================================================

    MISTRAL_ROOT_CAUSE = """Analyze this incident and provide 3-5 root cause hypotheses.

Evidence:
{evidence_summary}

Logs:
{logs_sample}

Anomalies:
{anomalies}

Alerts:
{alerts}

Return JSON array:
[{
  "hypothesis": "concise root cause",
  "supporting_evidence": ["key points"],
  "contradicting_evidence": [],
  "confidence": 0.85,
  "reasoning": "brief technical explanation"
}]

Be concise and focus on key technical factors."""

    MISTRAL_CORRELATION = """Find causal relationships in these events.

Events:
{events}

Deployments:
{deployments}

Metrics:
{metrics_summary}

Return JSON:
{
  "cascade_chain": [{"event": "desc", "timestamp": "ISO", "caused_by": "prev event"}],
  "triggering_event": {"event": "desc", "timestamp": "ISO", "confidence": 0.9, "reasoning": "why"},
  "correlations": [{"event_a": "desc", "event_b": "desc", "relationship": "causal|correlated", "confidence": 0.8}],
  "unusual_patterns": ["pattern 1", "pattern 2"]
}

Focus on timing and causality."""

    # ============================================================================
    # CODELLAMA Prompts - Code and log analysis with technical depth
    # ============================================================================

    CODELLAMA_LOG_ANALYSIS = """Analyze these application logs for patterns and issues.

**Logs:**
{logs_sample}

**Context:**
{context}

**Analysis Requirements:**
1. Identify error patterns and stack traces
2. Find timing correlations between errors
3. Detect code-level issues (exceptions, timeouts, etc.)
4. Identify resource exhaustion indicators
5. Locate configuration or dependency problems

**Output Format (JSON):**
{
  "error_patterns": [
    {
      "pattern": "exception type or message pattern",
      "occurrences": 15,
      "severity": "high|medium|low",
      "first_seen": "timestamp",
      "last_seen": "timestamp",
      "stack_trace_summary": "key stack frames"
    }
  ],
  "timing_correlations": [
    {
      "event_sequence": ["event 1", "event 2"],
      "time_delta_ms": 1500,
      "correlation_strength": 0.9
    }
  ],
  "code_issues": [
    {
      "issue": "connection leak",
      "evidence": ["unclosed connections", "pool exhaustion"],
      "suggested_fix": "add try-finally blocks"
    }
  ],
  "resource_indicators": {
    "memory_issues": true,
    "connection_pool_exhaustion": true,
    "thread_exhaustion": false
  }
}

Focus on code-level root causes."""

    CODELLAMA_CODE_ANALYSIS = """Analyze this code/configuration for potential issues.

**Code/Config:**
{code_sample}

**Incident Context:**
{incident_context}

**Analysis Focus:**
1. Identify bugs or anti-patterns
2. Find resource management issues
3. Detect configuration problems
4. Locate security vulnerabilities
5. Identify performance bottlenecks

**Output (JSON):**
{
  "issues_found": [
    {
      "type": "bug|performance|security|config",
      "severity": "critical|high|medium|low",
      "description": "specific issue",
      "location": "file:line or config key",
      "impact": "how this relates to incident",
      "fix_suggestion": "concrete fix"
    }
  ],
  "risk_assessment": {
    "overall_risk": "high|medium|low",
    "primary_concerns": ["concern 1", "concern 2"]
  }
}"""

    # ============================================================================
    # MIXTRAL Prompts - Complex multi-step reasoning with synthesis
    # ============================================================================

    MIXTRAL_COMPLEX_ANALYSIS = """Perform comprehensive incident analysis with multi-step reasoning.

**Incident Overview:**
{incident_summary}

**Evidence:**
{evidence_summary}

**Analysis Tasks:**

1. **Timeline Reconstruction:**
   - Identify event sequence
   - Determine causal relationships
   - Find triggering event

2. **Root Cause Hypotheses:**
   - Generate 3-5 hypotheses
   - Evaluate each against evidence
   - Score by likelihood

3. **Impact Assessment:**
   - User impact (scope and severity)
   - Business impact
   - Technical debt created

4. **Contributing Factors:**
   - Technical factors
   - Process factors
   - Human factors

5. **Preventive Recommendations:**
   - Immediate fixes
   - Long-term improvements
   - Monitoring enhancements

**Output Format (JSON):**
{
  "timeline": {
    "events": [...],
    "triggering_event": {...},
    "cascade_chain": [...]
  },
  "root_causes": [
    {
      "hypothesis": "...",
      "likelihood_score": 0.85,
      "evidence_support": {...},
      "reasoning": "..."
    }
  ],
  "impact": {
    "users_affected": "estimate",
    "duration_minutes": 120,
    "business_impact": "revenue loss / SLA breach",
    "technical_debt": ["debt 1", "debt 2"]
  },
  "contributing_factors": {
    "technical": [...],
    "process": [...],
    "human": [...]
  },
  "recommendations": {
    "immediate": [...],
    "long_term": [...],
    "monitoring": [...]
  }
}

Synthesize all evidence into coherent analysis."""

    MIXTRAL_HYPOTHESIS_SCORING = """Evaluate this hypothesis with comprehensive multi-factor scoring.

**Hypothesis:**
{hypothesis}

**Evidence:**
{evidence}

**Scoring Dimensions:**

1. **Evidence Support (0-1):**
   - How much evidence directly supports this?
   - Quality and quantity of supporting data

2. **Evidence Contradiction (0-1):**
   - Does evidence contradict this hypothesis?
   - Severity of contradictions

3. **Completeness (0-1):**
   - Does this explain all observed symptoms?
   - Are there unexplained aspects?

4. **Technical Plausibility (0-1):**
   - Is this technically feasible?
   - Does it align with system architecture?

5. **Precedent (0-1):**
   - Has this happened before?
   - Is this a known failure mode?

6. **Timeline Alignment (0-1):**
   - Do timings match the hypothesis?
   - Does event sequence make sense?

**Output (JSON):**
{
  "overall_score": 0.82,
  "dimension_scores": {
    "evidence_support": 0.85,
    "evidence_contradiction": 0.05,
    "completeness": 0.80,
    "plausibility": 0.90,
    "precedent": 0.75,
    "timeline_alignment": 0.88
  },
  "supporting_points": [
    "Specific evidence point 1",
    "Specific evidence point 2"
  ],
  "concerns": [
    "Specific concern 1"
  ],
  "confidence_level": "high|medium|low",
  "recommendation": "accept|investigate_further|reject",
  "reasoning": "Detailed multi-factor analysis"
}"""

    # ============================================================================
    # PHI Prompts - Lightweight, focused analysis for quick insights
    # ============================================================================

    PHI_QUICK_ANALYSIS = """Quick incident analysis.

Evidence:
{evidence_summary}

Provide:
1. Most likely root cause
2. Key supporting evidence (3 points max)
3. Confidence (0-1)
4. Next investigation step

JSON output:
{
  "root_cause": "concise cause",
  "evidence": ["point 1", "point 2", "point 3"],
  "confidence": 0.75,
  "next_step": "what to investigate next"
}

Be brief and actionable."""

    PHI_PATTERN_DETECTION = """Detect patterns in this data.

Data:
{data}

Find:
- Recurring patterns
- Anomalies
- Trends

JSON:
{
  "patterns": ["pattern 1", "pattern 2"],
  "anomalies": ["anomaly 1"],
  "trend": "increasing|decreasing|stable",
  "confidence": 0.8
}

Focus on key insights."""

    # ============================================================================
    # Prompt Template Mapping
    # ============================================================================

    MODEL_TEMPLATES = {
        PromptStyle.LLAMA2: {
            "root_cause": LLAMA2_ROOT_CAUSE,
            "five_whys": LLAMA2_FIVE_WHYS,
        },
        PromptStyle.MISTRAL: {
            "root_cause": MISTRAL_ROOT_CAUSE,
            "correlation": MISTRAL_CORRELATION,
        },
        PromptStyle.CODELLAMA: {
            "log_analysis": CODELLAMA_LOG_ANALYSIS,
            "code_analysis": CODELLAMA_CODE_ANALYSIS,
        },
        PromptStyle.MIXTRAL: {
            "complex_analysis": MIXTRAL_COMPLEX_ANALYSIS,
            "hypothesis_scoring": MIXTRAL_HYPOTHESIS_SCORING,
        },
        PromptStyle.PHI: {
            "quick_analysis": PHI_QUICK_ANALYSIS,
            "pattern_detection": PHI_PATTERN_DETECTION,
        },
    }

    @classmethod
    def get_prompt(cls, model_name: str, prompt_type: str, **kwargs) -> str:
        """Get formatted prompt for specific model.

        Args:
            model_name: Model name (llama2, mistral, etc.)
            prompt_type: Type of prompt (root_cause, five_whys, etc.)
            **kwargs: Variables to format into prompt

        Returns:
            Formatted prompt string
        """
        # Determine prompt style from model name
        model_base = model_name.split(':')[0].lower()
        style_map = {
            'llama2': PromptStyle.LLAMA2,
            'mistral': PromptStyle.MISTRAL,
            'codellama': PromptStyle.CODELLAMA,
            'mixtral': PromptStyle.MIXTRAL,
            'phi': PromptStyle.PHI,
        }

        style = style_map.get(model_base)
        if not style:
            # Default to mistral style for unknown models
            style = PromptStyle.MISTRAL

        # Get template
        templates = cls.MODEL_TEMPLATES.get(style, {})
        template = templates.get(prompt_type)

        if template is None:
            # Fallback to generic prompt
            return cls._generic_prompt(prompt_type, **kwargs)

        # Format template with provided variables
        try:
            return template.format(**kwargs)
        except KeyError as e:
            raise ValueError(f"Missing required variable for prompt: {e}")

    @classmethod
    def _generic_prompt(cls, prompt_type: str, **kwargs) -> str:
        """Generate generic prompt when model-specific one not available."""
        if prompt_type == "root_cause":
            return cls.MISTRAL_ROOT_CAUSE.format(**kwargs)
        elif prompt_type == "correlation":
            return cls.MISTRAL_CORRELATION.format(**kwargs)
        elif prompt_type == "five_whys":
            return cls.LLAMA2_FIVE_WHYS.format(**kwargs)
        else:
            # Very generic fallback
            context = "\n".join(f"{k}: {v}" for k, v in kwargs.items())
            return f"Analyze this incident data and provide insights:\n\n{context}\n\nProvide analysis in JSON format."
