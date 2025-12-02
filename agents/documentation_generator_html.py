"""HTML report generation for documentation generator."""

from typing import Dict, Any, List
from datetime import datetime


def generate_html_report(
    incident_data: Dict[str, Any],
    evidence: Dict[str, Any],
    timeline: List[Dict[str, Any]],
    analysis: Dict[str, Any],
    learning_insights: Dict[str, Any],
    json_report: Dict[str, Any],
    calculate_duration_func
) -> str:
    """Generate HTML report with styling.

    Args:
        incident_data: Incident information
        evidence: Evidence data
        timeline: Timeline events
        analysis: Root cause analysis
        learning_insights: Learning insights
        json_report: Full JSON report
        calculate_duration_func: Function to calculate incident duration

    Returns:
        HTML formatted report
    """
    incident_id = incident_data.get('incident_id', 'unknown')
    title = incident_data.get('title', 'Untitled Incident')
    severity = incident_data.get('severity', 'unknown').upper()

    # Calculate duration
    hours, minutes = calculate_duration_func(
        incident_data.get('start_time', ''),
        incident_data.get('end_time', '')
    )

    # Severity color mapping
    severity_colors = {
        'CRITICAL': '#dc3545',
        'HIGH': '#fd7e14',
        'MEDIUM': '#ffc107',
        'LOW': '#28a745'
    }
    severity_color = severity_colors.get(severity, '#6c757d')

    html = []

    # HTML Header and Styles
    html.append('<!DOCTYPE html>')
    html.append('<html lang="en">')
    html.append('<head>')
    html.append('<meta charset="UTF-8">')
    html.append('<meta name="viewport" content="width=device-width, initial-scale=1.0">')
    html.append(f'<title>Incident Report: {incident_id}</title>')
    html.append('<style>')
    html.append('''
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f8f9fa;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border-radius: 8px;
        }
        h1 {
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 20px;
        }
        h2 {
            color: #34495e;
            margin-top: 30px;
            margin-bottom: 15px;
            border-left: 4px solid #3498db;
            padding-left: 15px;
        }
        h3 {
            color: #5a6c7d;
            margin-top: 20px;
            margin-bottom: 10px;
        }
        .executive-summary {
            background: #e8f4f8;
            padding: 20px;
            border-radius: 6px;
            margin: 20px 0;
        }
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }
        .summary-item {
            padding: 10px;
            background: white;
            border-radius: 4px;
            border-left: 3px solid #3498db;
        }
        .summary-item strong {
            display: block;
            color: #2c3e50;
            margin-bottom: 5px;
        }
        .severity-badge {
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            color: white;
            font-weight: bold;
            font-size: 14px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #dee2e6;
        }
        th {
            background: #f8f9fa;
            color: #495057;
            font-weight: 600;
        }
        tr:hover {
            background: #f8f9fa;
        }
        .action-item {
            background: #fff;
            padding: 15px;
            margin: 10px 0;
            border-left: 4px solid #ffc107;
            border-radius: 4px;
        }
        .priority-high {
            border-left-color: #dc3545;
        }
        .priority-medium {
            border-left-color: #ffc107;
        }
        .priority-low {
            border-left-color: #28a745;
        }
        .pattern-box {
            background: #fff3cd;
            border: 1px solid #ffc107;
            padding: 15px;
            margin: 10px 0;
            border-radius: 4px;
        }
        .similar-incident {
            background: #f8f9fa;
            padding: 10px;
            margin: 8px 0;
            border-radius: 4px;
        }
        .footer {
            margin-top: 40px;
            padding-top: 20px;
            border-top: 2px solid #dee2e6;
            text-align: center;
            color: #6c757d;
            font-size: 14px;
        }
        ul, ol {
            margin-left: 20px;
            margin-bottom: 15px;
        }
        li {
            margin: 8px 0;
        }
        code {
            background: #f8f9fa;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: 'Courier New', monospace;
        }
        .badge {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
            margin-right: 5px;
        }
        .badge-high { background: #dc3545; color: white; }
        .badge-medium { background: #ffc107; color: #333; }
        .badge-low { background: #28a745; color: white; }
    ''')
    html.append('</style>')
    html.append('</head>')
    html.append('<body>')
    html.append('<div class="container">')

    # Title
    html.append(f'<h1>Incident Report: {incident_id}</h1>')
    html.append(f'<p style="font-size: 18px; color: #6c757d; margin-bottom: 20px;">{title}</p>')

    # Executive Summary
    html.append('<div class="executive-summary">')
    html.append('<h2 style="margin-top: 0; border: none; padding: 0;">Executive Summary</h2>')
    html.append('<div class="summary-grid">')

    html.append('<div class="summary-item">')
    html.append('<strong>Incident ID</strong>')
    html.append(f'{incident_id}')
    html.append('</div>')

    html.append('<div class="summary-item">')
    html.append('<strong>Duration</strong>')
    html.append(f'{hours}h {minutes}m')
    html.append('</div>')

    html.append('<div class="summary-item">')
    html.append('<strong>Severity</strong>')
    html.append(f'<span class="severity-badge" style="background-color: {severity_color};">{severity}</span>')
    html.append('</div>')

    html.append('<div class="summary-item">')
    html.append('<strong>Status</strong>')
    html.append(f'{incident_data.get("status", "unknown").title()}')
    html.append('</div>')

    html.append('<div class="summary-item">')
    html.append('<strong>Services Affected</strong>')
    html.append(f'{len(incident_data.get("affected_services", []))} services')
    html.append('</div>')

    root_causes = analysis.get('root_causes', [])
    if root_causes:
        html.append('<div class="summary-item" style="grid-column: 1 / -1;">')
        html.append('<strong>Root Cause</strong>')
        html.append(root_causes[0].get('description', 'Unknown'))
        html.append('</div>')

    html.append('</div>')  # summary-grid
    html.append('</div>')  # executive-summary

    # Timeline
    html.append('<h2>Timeline of Events</h2>')
    html.append('<table>')
    html.append('<thead>')
    html.append('<tr><th>Time</th><th>Event</th><th>Source</th><th>Severity</th></tr>')
    html.append('</thead>')
    html.append('<tbody>')

    for event in timeline[:20]:
        time_str = event.get('timestamp', '')
        if time_str:
            try:
                # Handle both 'Z' suffix and '+00:00Z' format
                time_str_clean = time_str.replace('+00:00Z', '+00:00').replace('Z', '+00:00')
                dt = datetime.fromisoformat(time_str_clean)
                time_str = dt.strftime('%H:%M:%S')
            except Exception:
                # Fallback to showing timestamp as-is
                time_str = time_str[:19] if len(time_str) >= 19 else time_str

        # Timeline events use 'message' field, not 'event'
        event_desc = event.get('message', event.get('event', 'No description'))[:60]
        source = event.get('source', 'unknown')
        severity_val = event.get('severity', 'info')

        html.append(f'<tr>')
        html.append(f'<td>{time_str}</td>')
        html.append(f'<td>{event_desc}</td>')
        html.append(f'<td><code>{source}</code></td>')
        html.append(f'<td>{severity_val}</td>')
        html.append(f'</tr>')

    if len(timeline) > 20:
        html.append(f'<tr><td colspan="4" style="text-align: center; color: #6c757d;"><em>... {len(timeline) - 20} more events</em></td></tr>')

    html.append('</tbody>')
    html.append('</table>')

    # Root Cause Analysis
    html.append('<h2>Root Cause Analysis</h2>')

    if 'five_whys' in analysis and analysis['five_whys'] is not None:
        html.append('<h3>The Five Whys</h3>')
        html.append('<ol>')
        five_whys = analysis['five_whys']
        for why in five_whys.get('whys', []):
            question = why.get('question', '')
            answer = why.get('answer', '')
            html.append(f'<li><strong>{question}</strong><br>{answer}</li>')
        html.append('</ol>')
        html.append(f'<p><strong>Final Root Cause:</strong> {five_whys.get("root_cause", "See analysis above")}</p>')

        if 'confidence' in five_whys:
            confidence_pct = int(five_whys['confidence'] * 100)
            html.append(f'<h3>Confidence Score: {confidence_pct}%</h3>')
    else:
        html.append('<h3>Identified Root Causes</h3>')
        html.append('<ul>')
        for cause in root_causes:
            component = cause.get('component')
            description = cause.get('description', 'No description available')

            if component:
                # Show component as heading with description
                html.append(f'<li><strong>{component}</strong>')
                html.append(f'<br>{description}')
            else:
                # No component, just show description
                html.append(f'<li>{description}')

            if 'confidence' in cause:
                conf = cause.get('confidence', 0)
                if isinstance(conf, (int, float)):
                    conf_pct = int(conf * 100)
                    html.append(f'<br><em>Confidence: {conf_pct}%</em>')
            html.append('</li>')
        html.append('</ul>')

    # Action Items
    action_items = json_report.get('action_items', [])
    if action_items:
        html.append('<h2>Action Items</h2>')
        for item in action_items:
            priority = item.get('priority', 'medium')
            status_icon = '✅' if item.get('status') == 'completed' else '⬜'
            html.append(f'<div class="action-item priority-{priority}">')
            html.append(f'<strong>{status_icon} [{priority.upper()}] {item.get("title", "Untitled")}</strong>')
            html.append(f'<p>{item.get("description", "No description")}</p>')
            html.append(f'<p style="color: #6c757d; font-size: 14px;">Owner: {item.get("owner", "TBD")}</p>')
            html.append('</div>')

    # Learning Insights
    formatted_learning = json_report.get('learning_insights', {})
    similar_incidents = formatted_learning.get('similar_incidents', [])
    detected_patterns = formatted_learning.get('detected_patterns', [])

    if similar_incidents or detected_patterns:
        html.append('<h2>Learning from History</h2>')

        if detected_patterns:
            html.append('<h3>Detected Patterns</h3>')
            for pattern in detected_patterns:
                severity = pattern.get('severity', 'medium')
                html.append(f'<div class="pattern-box">')
                html.append(f'<span class="badge badge-{severity}">{severity.upper()}</span>')
                html.append(f'<strong>{pattern.get("pattern", "Unknown")}</strong>')
                html.append(f'<p>{pattern.get("message", "No message")}</p>')
                html.append(f'<p style="font-size: 14px;">Occurrences: {pattern.get("occurrences", 0)}</p>')
                html.append('</div>')

        if similar_incidents:
            html.append('<h3>Similar Historical Incidents</h3>')
            for incident in similar_incidents[:5]:
                similarity_pct = int(incident.get('similarity_score', 0) * 100)
                html.append('<div class="similar-incident">')
                html.append(f'<strong>{incident.get("incident_id")}</strong> ({similarity_pct}% similar)')
                html.append(f'<br>{incident.get("title", "Untitled")}')
                html.append(f'<br><span class="badge badge-{incident.get("severity", "medium").lower()}">{incident.get("severity", "unknown").upper()}</span>')
                html.append('</div>')

    # Recommendations
    recommendations = json_report.get('recommendations', [])
    if recommendations:
        html.append('<h2>Recommendations</h2>')
        html.append('<ol>')
        for rec in recommendations:
            html.append(f'<li>{rec}</li>')
        html.append('</ol>')

    # Footer
    html.append('<div class="footer">')
    html.append('<p><em>Report generated automatically by Incident Intelligence System</em></p>')

    generated_at = json_report.get('report_metadata', {}).get('generated_at', '')
    if generated_at:
        try:
            dt = datetime.fromisoformat(generated_at.replace('Z', '+00:00'))
            html.append(f'<p>Generated at: {dt.strftime("%Y-%m-%d %H:%M:%S UTC")}</p>')
        except:
            html.append(f'<p>Generated at: {generated_at}</p>')

    correlation_id = json_report.get('report_metadata', {}).get('correlation_id', 'N/A')
    html.append(f'<p>Correlation ID: <code>{correlation_id}</code></p>')
    html.append('</div>')

    html.append('</div>')  # container
    html.append('</body>')
    html.append('</html>')

    return '\n'.join(html)
