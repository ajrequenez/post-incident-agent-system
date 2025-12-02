"""Documentation generator agent that creates incident reports."""

import asyncio
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

from agents.base_agent import BaseAgent
from protocols.a2a_protocol import Message, MessageType
from agents.documentation_generator_html import generate_html_report
from reasoning.providers.base_provider import BaseLLMProvider
from reasoning.analyzers.documentation_analyzer import DocumentationAnalyzer


class DocumentationGeneratorAgent(BaseAgent):
    """Agent responsible for generating incident documentation and reports."""

    def __init__(
        self,
        name: str,
        correlation_id: str,
        output_dir: str = ".",
        report_format: str = "json",
        tracer=None,
        llm_provider: Optional[BaseLLMProvider] = None
    ):
        """Initialize documentation generator.

        Args:
            name: Agent name
            correlation_id: Correlation ID for tracking
            output_dir: Directory to save reports
            report_format: Output format (json, markdown, html, all)
            tracer: Optional system tracer for observability
            llm_provider: Optional LLM provider for enhanced documentation
        """
        super().__init__(name, correlation_id, heartbeat_interval=30.0, tracer=tracer)
        self.output_dir = output_dir
        self.report_format = report_format.lower()
        self.llm_provider = llm_provider

        # Create documentation analyzer if LLM provider is available
        if self.llm_provider:
            self.documentation_analyzer = DocumentationAnalyzer(self.llm_provider)
        else:
            self.documentation_analyzer = None

    def has_llm(self) -> bool:
        """Check if this agent has an LLM provider configured.

        Returns:
            True if LLM provider is available
        """
        return self.llm_provider is not None

    async def process_task(self, message: Message):
        """Process documentation generation task.

        Args:
            message: Task message with all analysis data
        """
        incident_data = message.payload.get('incident', {})
        evidence = message.payload.get('evidence', {})
        timeline_data = message.payload.get('timeline', [])
        analysis = message.payload.get('analysis', {})
        learning_insights = message.payload.get('learning_insights', {})
        incident_id = incident_data.get('incident_id', 'unknown')

        # Handle both old format (list) and new format (dict with 'events' key)
        if isinstance(timeline_data, dict):
            timeline = timeline_data.get('events', [])
            timeline_enhanced = {
                'key_events': timeline_data.get('key_events', []),
                'phases': timeline_data.get('phases', []),
                'anomalies': timeline_data.get('anomalies', []),
                'summary': timeline_data.get('summary', ''),
                'enhanced': timeline_data.get('enhanced', False)
            }
        else:
            timeline = timeline_data
            timeline_enhanced = {}

        self.logger.info(f"Generating documentation for incident: {incident_id}")

        try:
            # Simulate documentation generation
            await asyncio.sleep(0.5)  # Simulate async work

            report = await self._generate_report(incident_data, evidence, timeline, analysis, learning_insights)

            # Generate reports in requested format(s)
            report_paths = []
            formats_to_generate = ['json', 'markdown', 'html'] if self.report_format == 'all' else [self.report_format]

            for fmt in formats_to_generate:
                if fmt == 'json':
                    path = f"{self.output_dir}/incident_report_{incident_id}.json"
                    with open(path, 'w') as f:
                        json.dump(report, f, indent=2)
                    report_paths.append(path)

                elif fmt == 'markdown':
                    path = f"{self.output_dir}/incident_report_{incident_id}.md"
                    markdown_content = self._generate_markdown_report(
                        incident_data, evidence, timeline, analysis, learning_insights, report
                    )
                    with open(path, 'w') as f:
                        f.write(markdown_content)
                    report_paths.append(path)

                elif fmt == 'html':
                    path = f"{self.output_dir}/incident_report_{incident_id}.html"
                    html_content = self._generate_html_report(
                        incident_data, evidence, timeline, analysis, learning_insights, report
                    )
                    with open(path, 'w') as f:
                        f.write(html_content)
                    report_paths.append(path)

            # Use first path for backward compatibility
            report_path = report_paths[0] if report_paths else f"{self.output_dir}/incident_report_{incident_id}.json"

            # Send completion message back to orchestrator
            response = Message(
                msg_type=MessageType.DOCUMENTATION_GENERATED,
                sender=self.name,
                receiver=message.sender,
                payload={
                    'report': report,
                    'report_path': report_path,
                    'report_paths': report_paths,
                    'incident_id': incident_id
                },
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )

            await self.send_message(response)

            self.logger.info(f"Documentation generated for incident: {incident_id} in {len(report_paths)} format(s): {', '.join(report_paths)}")

        except Exception as e:
            self.logger.error(f"Failed to generate documentation: {e}", exc_info=True)
            error_response = Message(
                msg_type=MessageType.TASK_FAILED,
                sender=self.name,
                receiver=message.sender,
                payload={'error': str(e), 'incident_id': incident_id},
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )
            await self.send_message(error_response)

    async def _generate_report(
        self,
        incident_data: Dict[str, Any],
        evidence: Dict[str, Any],
        timeline: List[Dict[str, Any]],
        analysis: Dict[str, Any],
        learning_insights: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate comprehensive incident report.

        Args:
            incident_data: Original incident information
            evidence: Collected evidence
            timeline: Event timeline
            analysis: Root cause analysis
            learning_insights: Learning insights from pattern detection

        Returns:
            Complete incident report
        """
        evidence_summary = {
            'logs_collected': len(evidence.get('logs', [])),
            'metrics_collected': len(evidence.get('metrics', [])),
            'alerts_collected': len(evidence.get('alerts', [])),
            'traces_collected': len(evidence.get('traces', [])),
            'slack_messages_collected': len(evidence.get('slack_messages', [])),
            'simulated_metrics_collected': len(evidence.get('simulated_metrics', [])),
            'anomalies_detected': len(evidence.get('metric_anomalies', []))
        }

        # Build base report
        report = {
            'report_metadata': {
                'report_id': f"RPT-{incident_data.get('incident_id', 'unknown')}",
                'generated_at': datetime.utcnow().isoformat() + 'Z',
                'correlation_id': self.correlation_id
            },
            'incident_summary': {
                'incident_id': incident_data.get('incident_id'),
                'title': incident_data.get('title'),
                'severity': incident_data.get('severity'),
                'status': incident_data.get('status'),
                'start_time': incident_data.get('start_time'),
                'end_time': incident_data.get('end_time'),
                'affected_services': incident_data.get('affected_services', [])
            },
            'evidence_summary': evidence_summary,
            'timeline': {
                'total_events': len(timeline),
                'first_event': timeline[0] if timeline else None,
                'last_event': timeline[-1] if timeline else None,
                'events': timeline
            },
            'root_cause_analysis': analysis,
            'learning_insights': self._format_learning_insights(learning_insights),
            'recommendations': self._generate_recommendations(analysis, learning_insights),
            'action_items': self._generate_action_items(analysis)
        }

        # Enhance report with LLM if available
        if self.documentation_analyzer:
            self.logger.info("Enhancing documentation with LLM analysis...")
            try:
                enhanced_docs = await self.documentation_analyzer.enhance_documentation(
                    incident_data=incident_data,
                    evidence_summary=evidence_summary,
                    timeline=timeline,
                    analysis=analysis,
                    learning_insights=learning_insights
                )

                # Add enhanced documentation to report
                report['enhanced_documentation'] = {
                    'enhanced': True,
                    'executive_summary': enhanced_docs.get('executive_summary', {}),
                    'key_metrics': enhanced_docs.get('key_metrics', {}),
                    'technical_summary': enhanced_docs.get('technical_summary', {}),
                    'impact_assessment': enhanced_docs.get('impact_assessment', {}),
                    'impact_score': enhanced_docs.get('impact_score', {}),
                    'lessons_learned': enhanced_docs.get('lessons_learned', {}),
                    'organizational_themes': enhanced_docs.get('organizational_themes', []),
                    'follow_up_actions': enhanced_docs.get('follow_up_actions', []),
                    'llm_provider': enhanced_docs.get('llm_provider'),
                    'llm_model': enhanced_docs.get('llm_model'),
                }

                # Merge enhanced action items with basic ones
                enhanced_actions = enhanced_docs.get('enhanced_action_items', [])
                quick_wins = enhanced_docs.get('quick_wins', [])
                if enhanced_actions or quick_wins:
                    report['action_items'] = self._merge_action_items(
                        report['action_items'],
                        enhanced_actions,
                        quick_wins
                    )

                self.logger.info(
                    f"Documentation enhanced with LLM "
                    f"(provider: {enhanced_docs.get('llm_provider')}, "
                    f"model: {enhanced_docs.get('llm_model')})"
                )
            except Exception as e:
                self.logger.warning(f"LLM enhancement failed, using basic documentation: {e}")
                report['enhanced_documentation'] = {
                    'enhanced': False,
                    'error': str(e)
                }
        else:
            report['enhanced_documentation'] = {'enhanced': False}

        self.logger.info("Incident report generated successfully")

        return report

    def _merge_action_items(
        self,
        basic_items: List[Dict[str, Any]],
        enhanced_items: List[Dict[str, Any]],
        quick_wins: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Merge basic and enhanced action items.

        Args:
            basic_items: Basic action items from rule-based generation
            enhanced_items: Enhanced action items from LLM
            quick_wins: Quick win recommendations from LLM

        Returns:
            Merged and prioritized action items
        """
        merged = []

        # Add enhanced items first (typically more detailed)
        for item in enhanced_items:
            merged.append({
                'id': item.get('id', f'ACTION-E{len(merged)+1}'),
                'priority': item.get('priority', 'medium'),
                'title': item.get('title', 'Enhanced action'),
                'description': item.get('description', ''),
                'category': item.get('category', 'general'),
                'owner': item.get('owner_suggestion', 'TBD'),
                'status': 'open',
                'source': 'llm_enhanced',
                'effort': item.get('effort'),
                'timeline': item.get('timeline'),
                'success_criteria': item.get('success_criteria'),
            })

        # Add quick wins with high priority marker
        for i, qw in enumerate(quick_wins):
            merged.append({
                'id': f'QUICKWIN-{i+1}',
                'priority': 'high',
                'title': f"[Quick Win] {qw.get('action', 'Quick action')}",
                'description': qw.get('action', ''),
                'owner': 'TBD',
                'status': 'open',
                'source': 'llm_quick_win',
                'effort': qw.get('effort', 'minimal'),
                'expected_impact': qw.get('impact'),
            })

        # Add basic items that don't overlap with enhanced ones
        basic_titles = {item.get('title', '').lower() for item in basic_items}
        enhanced_titles = {item.get('title', '').lower() for item in merged}

        for item in basic_items:
            title_lower = item.get('title', '').lower()
            # Check for significant overlap
            has_overlap = any(
                title_lower in enhanced or enhanced in title_lower
                for enhanced in enhanced_titles
                if len(enhanced) > 10
            )
            if not has_overlap:
                item['source'] = 'rule_based'
                merged.append(item)

        # Sort by priority
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        merged.sort(key=lambda x: priority_order.get(x.get('priority', 'medium'), 2))

        return merged

    def _format_learning_insights(self, learning_insights: Dict[str, Any]) -> Dict[str, Any]:
        """Format learning insights for the report.

        Args:
            learning_insights: Raw learning insights from learning agent

        Returns:
            Formatted learning insights
        """
        if not learning_insights:
            return {
                'similar_incidents': [],
                'detected_patterns': [],
                'preventive_measures': [],
                'pattern_statistics': {}
            }

        similar_incidents = learning_insights.get('similar_incidents', [])
        detected_patterns = learning_insights.get('detected_patterns', [])
        preventive_measures = learning_insights.get('preventive_measures', [])
        pattern_stats = learning_insights.get('pattern_stats', {})

        return {
            'similar_incidents': [
                {
                    'incident_id': incident.get('incident_id'),
                    'similarity_score': incident.get('score'),
                    'title': incident.get('data', {}).get('title'),
                    'severity': incident.get('data', {}).get('severity'),
                    'stored_at': incident.get('stored_at')
                }
                for incident in similar_incidents
            ],
            'detected_patterns': [
                {
                    'type': pattern.get('type'),
                    'pattern': pattern.get('pattern'),
                    'occurrences': pattern.get('occurrences'),
                    'severity': pattern.get('severity'),
                    'message': pattern.get('message'),
                    'related_incidents': pattern.get('related_incidents', [])
                }
                for pattern in detected_patterns
            ],
            'preventive_measures': [
                {
                    'priority': measure.get('priority'),
                    'category': measure.get('category'),
                    'measure': measure.get('measure'),
                    'reasoning': measure.get('reasoning'),
                    'based_on': measure.get('based_on')
                }
                for measure in preventive_measures
            ],
            'pattern_statistics': pattern_stats
        }

    def _generate_recommendations(self, analysis: Dict[str, Any], learning_insights: Dict[str, Any] = None) -> List[str]:
        """Generate recommendations based on analysis and learning insights.

        Args:
            analysis: Root cause analysis
            learning_insights: Learning insights from pattern detection

        Returns:
            List of recommendations
        """
        recommendations = []

        # Add recommendations from traditional analysis
        failure_pattern = analysis.get('failure_pattern')

        if failure_pattern == 'cascade':
            recommendations.append("Implement circuit breakers to prevent cascade failures")
            recommendations.append("Add rate limiting and backpressure mechanisms")
        elif failure_pattern == 'performance_degradation':
            recommendations.append("Set up proactive monitoring and alerting for performance metrics")
            recommendations.append("Implement auto-scaling policies")
        elif failure_pattern == 'single_point_failure':
            recommendations.append("Introduce redundancy for critical components")
            recommendations.append("Implement health checks and automatic failover")

        if analysis.get('affected_components'):
            recommendations.append("Review and strengthen monitoring for affected components")

        # Add high-priority preventive measures from learning
        if learning_insights:
            preventive_measures = learning_insights.get('preventive_measures', [])
            for measure in preventive_measures:
                if measure.get('priority') == 'high':
                    recommendations.append(f"[Pattern-Based] {measure.get('measure')}")

        return recommendations

    def _generate_action_items(self, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate action items based on analysis.

        Args:
            analysis: Root cause analysis

        Returns:
            List of action items
        """
        action_items = []

        for i, root_cause in enumerate(analysis.get('root_causes', []), 1):
            component = root_cause.get('component')
            description = root_cause.get('description', 'Unknown issue')

            # Create meaningful title based on what's available
            if component:
                title = f"Fix root cause in {component}"
            else:
                # Use first 60 chars of description as title
                title = description[:60] + ('...' if len(description) > 60 else '')

            action_items.append({
                'id': f"ACTION-{i}",
                'priority': 'high',
                'title': title,
                'description': description,
                'owner': 'TBD',
                'status': 'open'
            })

        for i, factor in enumerate(analysis.get('contributing_factors', []), len(action_items) + 1):
            component = factor.get('component')
            factor_desc = factor.get('factor', 'Unknown factor')

            # Create meaningful title based on what's available
            if component:
                title = f"Address contributing factor in {component}"
            else:
                # Use first 60 chars of factor description as title
                title = factor_desc[:60] + ('...' if len(factor_desc) > 60 else '')

            action_items.append({
                'id': f"ACTION-{i}",
                'priority': 'medium',
                'title': title,
                'description': factor_desc,
                'owner': 'TBD',
                'status': 'open'
            })

        return action_items

    def _calculate_incident_duration(self, start_time: str, end_time: str) -> Tuple[int, int]:
        """Calculate incident duration in hours and minutes.

        Args:
            start_time: Incident start time (ISO format)
            end_time: Incident end time (ISO format)

        Returns:
            Tuple of (hours, minutes)
        """
        try:
            start = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            duration = end - start
            hours = duration.seconds // 3600
            minutes = (duration.seconds % 3600) // 60
            return (hours, minutes)
        except Exception:
            return (0, 0)

    def _generate_ascii_chart(self, data_points: List[Tuple[str, float]], chart_type: str = "line", height: int = 10, width: int = 60) -> str:
        """Generate ASCII chart for visualizing metrics.

        Args:
            data_points: List of (label, value) tuples
            chart_type: Type of chart (line, bar)
            height: Chart height in characters
            width: Chart width in characters

        Returns:
            ASCII chart as string
        """
        if not data_points:
            return "No data available"

        values = [v for _, v in data_points]
        labels = [l for l, _ in data_points]

        if not values or max(values) == 0:
            return "No data to visualize"

        min_val = min(values)
        max_val = max(values)
        range_val = max_val - min_val if max_val != min_val else 1

        chart_lines = []

        if chart_type == "line":
            # Create line chart
            for i in range(height, 0, -1):
                threshold = min_val + (range_val * i / height)
                line = f"{threshold:6.1f} |"

                for val in values:
                    if val >= threshold:
                        line += "█"
                    else:
                        line += " "
                chart_lines.append(line)

            # Add x-axis
            chart_lines.append("       +" + "-" * len(values))

            # Add labels (sample every few points if too many)
            label_line = "        "
            step = max(1, len(labels) // 10)
            for i, label in enumerate(labels):
                if i % step == 0:
                    label_line += label[:6].ljust(6)
            chart_lines.append(label_line)

        elif chart_type == "bar":
            # Create bar chart (horizontal)
            max_label_len = max(len(l) for l in labels) if labels else 10

            for label, value in data_points[:20]:  # Limit to 20 bars
                normalized = int((value - min_val) / range_val * width) if range_val > 0 else 0
                bar = "█" * normalized
                chart_lines.append(f"{label[:max_label_len].rjust(max_label_len)} | {bar} {value:.1f}")

        return "\n".join(chart_lines)

    def _generate_markdown_report(
        self,
        incident_data: Dict[str, Any],
        evidence: Dict[str, Any],
        timeline: List[Dict[str, Any]],
        analysis: Dict[str, Any],
        learning_insights: Dict[str, Any],
        json_report: Dict[str, Any]
    ) -> str:
        """Generate comprehensive markdown report.

        Args:
            incident_data: Incident information
            evidence: Evidence data
            timeline: Timeline events
            analysis: Root cause analysis
            learning_insights: Learning insights
            json_report: Full JSON report

        Returns:
            Markdown formatted report
        """
        incident_id = incident_data.get('incident_id', 'unknown')
        title = incident_data.get('title', 'Untitled Incident')
        severity = incident_data.get('severity', 'unknown').upper()

        # Calculate duration
        hours, minutes = self._calculate_incident_duration(
            incident_data.get('start_time', ''),
            incident_data.get('end_time', '')
        )

        # Build markdown
        md = []
        md.append(f"# Incident Report: {incident_id}")
        md.append("")
        md.append(f"**{title}**")
        md.append("")
        md.append("---")
        md.append("")

        # Executive Summary
        md.append("## Executive Summary")
        md.append("")
        md.append(f"- **Incident ID**: {incident_id}")
        md.append(f"- **Incident Duration**: {hours} hours {minutes} minutes")
        md.append(f"- **Severity**: {severity}")
        md.append(f"- **Status**: {incident_data.get('status', 'unknown').title()}")
        md.append(f"- **Services Affected**: {', '.join(incident_data.get('affected_services', []))}")

        # Root cause summary
        root_causes = analysis.get('root_causes', [])
        if root_causes:
            primary_cause = root_causes[0].get('description', 'Unknown')
            md.append(f"- **Root Cause**: {primary_cause}")

        # Customer impact (if available)
        if 'initial_impact' in incident_data:
            md.append(f"- **Customer Impact**: {incident_data.get('initial_impact')}")

        md.append("")

        # Timeline of Events
        md.append("## Timeline of Events")
        md.append("")
        md.append("| Time | Event | Source | Severity |")
        md.append("|------|-------|--------|----------|")

        for event in timeline[:20]:  # Limit to first 20 events
            time_str = event.get('timestamp', '')
            if time_str:
                try:
                    # Handle both 'Z' suffix and '+00:00Z' format
                    time_str_clean = time_str.replace('+00:00Z', '+00:00').replace('Z', '+00:00')
                    dt = datetime.fromisoformat(time_str_clean)
                    time_str = dt.strftime('%H:%M:%S')
                except Exception as e:
                    # Fallback to showing timestamp as-is
                    time_str = time_str[:19] if len(time_str) >= 19 else time_str

            # Timeline events use 'message' field, not 'event'
            event_desc = event.get('message', event.get('event', 'No description'))[:60]
            source = event.get('source', 'unknown')
            severity = event.get('severity', 'info')

            md.append(f"| {time_str} | {event_desc} | {source} | {severity} |")

        if len(timeline) > 20:
            md.append(f"| ... | *({len(timeline) - 20} more events)* | | |")

        md.append("")

        # Root Cause Analysis
        md.append("## Root Cause Analysis")
        md.append("")

        # Five Whys (if available from LLM analysis)
        if 'five_whys' in analysis and analysis['five_whys'] is not None:
            md.append("### The Five Whys")
            md.append("")
            five_whys = analysis['five_whys']
            whys = five_whys.get('whys', [])
            for why in whys:
                depth = why.get('depth', 0)
                question = why.get('question', '')
                answer = why.get('answer', '')
                md.append(f"{depth}. **{question}**")
                md.append(f"   - {answer}")

            md.append("")
            md.append(f"**Final Root Cause**: {five_whys.get('root_cause', 'See analysis above')}")
            md.append("")

            if 'confidence' in five_whys:
                confidence_pct = int(five_whys['confidence'] * 100)
                md.append(f"### Confidence Score: {confidence_pct}%")
                md.append("")
        else:
            # Traditional root cause list
            md.append("### Identified Root Causes")
            md.append("")
            for i, cause in enumerate(root_causes, 1):
                # Use component if available, otherwise just show the description
                component = cause.get('component')
                description = cause.get('description', 'No description available')

                if component:
                    md.append(f"{i}. **{component}**")
                    md.append(f"   - {description}")
                else:
                    # No component, just show description as the main point
                    md.append(f"{i}. {description}")

                if 'confidence' in cause:
                    conf = cause.get('confidence', 0)
                    if isinstance(conf, (int, float)):
                        conf_pct = int(conf * 100)
                        md.append(f"   - Confidence: {conf_pct}%")
            md.append("")

        # Failure Pattern
        failure_pattern = analysis.get('failure_pattern')
        if failure_pattern and failure_pattern != 'unknown':
            md.append(f"**Failure Pattern**: {failure_pattern.replace('_', ' ').title()}")
            md.append("")

        # Contributing Factors
        contributing_factors = analysis.get('contributing_factors', [])
        if contributing_factors:
            md.append("### Contributing Factors")
            md.append("")
            for factor in contributing_factors:
                md.append(f"- {factor.get('factor', 'Unknown factor')}")
            md.append("")

        # ASCII Charts for Metrics (if available)
        if evidence.get('metric_anomalies'):
            md.append("## Metrics Visualization")
            md.append("")
            md.append("### Anomaly Detection")
            md.append("")
            md.append("```")

            # Create chart from anomalies
            anomalies = evidence['metric_anomalies'][:30]
            chart_data = [
                (anomaly.get('metric_name', '')[:10], anomaly.get('severity_score', 0))
                for anomaly in anomalies
            ]
            if chart_data:
                md.append(self._generate_ascii_chart(chart_data, chart_type="bar", height=10, width=40))
            md.append("```")
            md.append("")

        # Impact Assessment
        md.append("## Impact Assessment")
        md.append("")
        md.append(f"- **Downtime**: {hours}h {minutes}m")
        md.append(f"- **Affected Services**: {len(incident_data.get('affected_services', []))}")
        md.append(f"- **Severity Level**: {severity}")
        md.append("")

        # Evidence Summary
        evidence_summary = json_report.get('evidence_summary', {})
        md.append("### Evidence Collected")
        md.append("")
        md.append(f"- Logs: {evidence_summary.get('logs_collected', 0)}")
        md.append(f"- Metrics: {evidence_summary.get('metrics_collected', 0)}")
        md.append(f"- Alerts: {evidence_summary.get('alerts_collected', 0)}")
        md.append(f"- Traces: {evidence_summary.get('traces_collected', 0)}")
        if evidence_summary.get('slack_messages_collected', 0) > 0:
            md.append(f"- Slack Messages: {evidence_summary.get('slack_messages_collected', 0)}")
        if evidence_summary.get('anomalies_detected', 0) > 0:
            md.append(f"- Anomalies Detected: {evidence_summary.get('anomalies_detected', 0)}")
        md.append("")

        # Recommendations
        recommendations = json_report.get('recommendations', [])
        if recommendations:
            md.append("## Recommendations")
            md.append("")
            for i, rec in enumerate(recommendations, 1):
                md.append(f"{i}. {rec}")
            md.append("")

        # Action Items
        action_items = json_report.get('action_items', [])
        if action_items:
            md.append("## Action Items")
            md.append("")
            for item in action_items:
                status_icon = "✅" if item.get('status') == 'completed' else "⬜"
                priority = item.get('priority', 'medium').upper()
                md.append(f"- [{status_icon}] **[{priority}]** {item.get('title', 'Untitled')}")
                md.append(f"  - {item.get('description', 'No description')}")
                md.append(f"  - Owner: {item.get('owner', 'TBD')}")
            md.append("")

        # Learning Insights
        formatted_learning = json_report.get('learning_insights', {})
        similar_incidents = formatted_learning.get('similar_incidents', [])
        detected_patterns = formatted_learning.get('detected_patterns', [])
        preventive_measures = formatted_learning.get('preventive_measures', [])

        if similar_incidents or detected_patterns:
            md.append("## Learning from History")
            md.append("")

            if similar_incidents:
                md.append("### Similar Historical Incidents")
                md.append("")
                for incident in similar_incidents[:5]:
                    similarity_pct = int(incident.get('similarity_score', 0) * 100)
                    md.append(f"- **{incident.get('incident_id')}**: {incident.get('title', 'Untitled')} ({similarity_pct}% similar)")
                    md.append(f"  - Severity: {incident.get('severity', 'unknown').upper()}")
                md.append("")

            if detected_patterns:
                md.append("### Detected Patterns")
                md.append("")
                for pattern in detected_patterns:
                    pattern_type = pattern.get('type', 'unknown').replace('_', ' ').title()
                    severity = pattern.get('severity', 'unknown').upper()
                    md.append(f"- **[{severity}] {pattern_type}**: {pattern.get('message', 'No message')}")
                    md.append(f"  - Pattern: {pattern.get('pattern', 'Unknown')}")
                    md.append(f"  - Occurrences: {pattern.get('occurrences', 0)}")
                md.append("")

            if preventive_measures:
                md.append("### Preventive Measures")
                md.append("")
                md.append("Based on historical patterns and similar incidents:")
                md.append("")
                for measure in preventive_measures[:10]:
                    priority = measure.get('priority', 'medium').upper()
                    category = measure.get('category', 'general').replace('_', ' ').title()
                    md.append(f"- **[{priority}] [{category}]** {measure.get('measure', 'No description')}")
                    md.append(f"  - Reasoning: {measure.get('reasoning', 'N/A')}")
                md.append("")

        # Lessons Learned
        md.append("## Lessons Learned")
        md.append("")
        md.append("Key takeaways from this incident:")
        md.append("")

        # Generate lessons from analysis
        if failure_pattern == 'cascade':
            md.append("- Cascading failures can be prevented with proper circuit breakers")
            md.append("- Service dependencies should be clearly mapped and monitored")
        elif failure_pattern == 'performance_degradation':
            md.append("- Early detection of performance degradation is crucial")
            md.append("- Proactive monitoring and alerting should be enhanced")

        if detected_patterns:
            for pattern in detected_patterns[:2]:
                md.append(f"- Pattern detected: {pattern.get('message', 'Unknown pattern')}")

        md.append("")

        # Footer
        md.append("---")
        md.append("")
        md.append("*Report generated automatically by Incident Intelligence System*")
        md.append("")
        generated_at = json_report.get('report_metadata', {}).get('generated_at', '')
        if generated_at:
            try:
                dt = datetime.fromisoformat(generated_at.replace('Z', '+00:00'))
                md.append(f"*Generated at: {dt.strftime('%Y-%m-%d %H:%M:%S UTC')}*")
            except:
                md.append(f"*Generated at: {generated_at}*")
        md.append(f"*Correlation ID: {json_report.get('report_metadata', {}).get('correlation_id', 'N/A')}*")
        md.append("")

        return "\n".join(md)

    def _generate_html_report(
        self,
        incident_data: Dict[str, Any],
        evidence: Dict[str, Any],
        timeline: List[Dict[str, Any]],
        analysis: Dict[str, Any],
        learning_insights: Dict[str, Any],
        json_report: Dict[str, Any]
    ) -> str:
        """Generate HTML report with styling.

        Args:
            incident_data: Incident information
            evidence: Evidence data
            timeline: Timeline events
            analysis: Root cause analysis
            learning_insights: Learning insights
            json_report: Full JSON report

        Returns:
            HTML formatted report
        """
        return generate_html_report(
            incident_data,
            evidence,
            timeline,
            analysis,
            learning_insights,
            json_report,
            self._calculate_incident_duration
        )
