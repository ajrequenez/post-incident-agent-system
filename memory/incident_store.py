"""Incident storage and pattern detection system."""

import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
from collections import defaultdict, Counter
import re


class IncidentStore:
    """Store and search incidents with pattern detection.

    Provides simple keyword-based similarity search and tracks
    recurring patterns across incidents.
    """

    def __init__(self, storage_dir: str = "memory/incidents"):
        """Initialize incident store.

        Args:
            storage_dir: Directory for storing incident data
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        self.incidents_file = self.storage_dir / "incidents.json"
        self.patterns_file = self.storage_dir / "patterns.json"

        # Load existing data
        self.incidents = self._load_incidents()
        self.patterns = self._load_patterns()

    def store_incident(self, incident: Dict[str, Any]) -> str:
        """Store an incident in the database.

        Args:
            incident: Incident data including report and analysis

        Returns:
            Incident ID
        """
        incident_id = incident.get('incident_id', f"INC-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}")

        # Extract keywords for search
        keywords = self._extract_keywords(incident)

        # Store incident with metadata
        stored_incident = {
            'incident_id': incident_id,
            'stored_at': datetime.utcnow().isoformat() + 'Z',
            'keywords': keywords,
            'data': incident
        }

        self.incidents[incident_id] = stored_incident
        self._save_incidents()

        # Update patterns
        self._update_patterns(incident)

        return incident_id

    def search_similar(self, incident: Dict[str, Any], limit: int = 5) -> List[Dict[str, Any]]:
        """Search for similar incidents using keyword matching.

        Args:
            incident: Incident to find matches for
            limit: Maximum number of results

        Returns:
            List of similar incidents with similarity scores
        """
        if not self.incidents:
            return []

        query_keywords = self._extract_keywords(incident)

        # Calculate similarity scores
        similarities = []
        for inc_id, stored_inc in self.incidents.items():
            score = self._calculate_similarity(query_keywords, stored_inc['keywords'])
            if score > 0:
                similarities.append({
                    'incident_id': inc_id,
                    'score': score,
                    'data': stored_inc['data'],
                    'stored_at': stored_inc['stored_at']
                })

        # Sort by score and return top results
        similarities.sort(key=lambda x: x['score'], reverse=True)
        return similarities[:limit]

    def detect_patterns(self, incident: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect patterns related to this incident.

        Args:
            incident: Current incident data

        Returns:
            List of detected patterns
        """
        detected = []

        # Check for recurring root causes
        root_cause_pattern = self._check_recurring_root_cause(incident)
        if root_cause_pattern:
            detected.append(root_cause_pattern)

        # Check for time patterns
        time_pattern = self._check_time_pattern(incident)
        if time_pattern:
            detected.append(time_pattern)

        # Check for deployment correlations
        deployment_pattern = self._check_deployment_pattern(incident)
        if deployment_pattern:
            detected.append(deployment_pattern)

        # Check for team patterns
        team_pattern = self._check_team_pattern(incident)
        if team_pattern:
            detected.append(team_pattern)

        return detected

    def get_pattern_stats(self) -> Dict[str, Any]:
        """Get statistics about detected patterns.

        Returns:
            Pattern statistics
        """
        return {
            'total_incidents': len(self.incidents),
            'patterns': self.patterns,
            'pattern_counts': {
                'recurring_root_causes': len(self.patterns.get('recurring_root_causes', {})),
                'time_patterns': len(self.patterns.get('time_patterns', {})),
                'deployment_correlations': len(self.patterns.get('deployment_correlations', {})),
                'team_patterns': len(self.patterns.get('team_patterns', {}))
            }
        }

    def _extract_keywords(self, incident: Dict[str, Any]) -> List[str]:
        """Extract searchable keywords from incident.

        Args:
            incident: Incident data

        Returns:
            List of keywords
        """
        keywords = []

        # Extract from title
        if 'title' in incident:
            keywords.extend(self._tokenize(incident['title']))

        # Extract from root cause analysis
        if 'root_cause_analysis' in incident:
            rca = incident['root_cause_analysis']

            # Root causes
            for rc in rca.get('root_causes', []):
                if 'description' in rc:
                    keywords.extend(self._tokenize(rc['description']))
                if 'hypothesis' in rc:
                    keywords.extend(self._tokenize(rc['hypothesis']))

            # Failure pattern
            if 'failure_pattern' in rca:
                keywords.append(rca['failure_pattern'])

            # Affected components
            keywords.extend(rca.get('affected_components', []))

        # Extract from affected services
        keywords.extend(incident.get('affected_services', []))

        # Extract from severity
        if 'severity' in incident:
            keywords.append(incident['severity'])

        # Deduplicate and lowercase
        keywords = list(set(k.lower() for k in keywords if k))

        return keywords

    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text into keywords.

        Args:
            text: Text to tokenize

        Returns:
            List of tokens
        """
        # Remove special characters and split
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        tokens = text.split()

        # Filter stopwords
        stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                    'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
                    'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
                    'would', 'could', 'should', 'may', 'might', 'can', 'this', 'that'}

        tokens = [t for t in tokens if t not in stopwords and len(t) > 2]

        return tokens

    def _calculate_similarity(self, keywords1: List[str], keywords2: List[str]) -> float:
        """Calculate similarity score between two keyword sets.

        Args:
            keywords1: First keyword set
            keywords2: Second keyword set

        Returns:
            Similarity score (0.0 to 1.0)
        """
        if not keywords1 or not keywords2:
            return 0.0

        set1 = set(keywords1)
        set2 = set(keywords2)

        # Jaccard similarity
        intersection = len(set1 & set2)
        union = len(set1 | set2)

        if union == 0:
            return 0.0

        return intersection / union

    def _check_recurring_root_cause(self, incident: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check for recurring root cause patterns.

        Args:
            incident: Current incident

        Returns:
            Pattern if detected, None otherwise
        """
        if 'root_cause_analysis' not in incident:
            return None

        rca = incident['root_cause_analysis']
        root_causes = rca.get('root_causes', [])

        if not root_causes:
            return None

        # Get the primary root cause
        primary_rc = root_causes[0]
        rc_desc = primary_rc.get('description', '') or primary_rc.get('hypothesis', '')

        if not rc_desc:
            return None

        # Extract key terms from root cause
        rc_keywords = set(self._tokenize(rc_desc))

        # Check against stored patterns
        recurring = self.patterns.get('recurring_root_causes', {})

        for pattern_key, pattern_data in recurring.items():
            pattern_keywords = set(pattern_data['keywords'])
            similarity = len(rc_keywords & pattern_keywords) / max(len(rc_keywords), len(pattern_keywords))

            if similarity > 0.6 and pattern_data['count'] >= 2:  # 60% similarity, seen 2+ times
                return {
                    'type': 'recurring_root_cause',
                    'pattern': pattern_data['description'],
                    'occurrences': pattern_data['count'] + 1,
                    'severity': 'high' if pattern_data['count'] >= 5 else 'medium',
                    'message': f"This root cause has occurred {pattern_data['count']} times before",
                    'related_incidents': pattern_data['incidents'][-3:]  # Last 3 incidents
                }

        return None

    def _check_time_pattern(self, incident: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check for time-based patterns.

        Args:
            incident: Current incident

        Returns:
            Pattern if detected, None otherwise
        """
        if 'start_time' not in incident:
            return None

        try:
            start_time = datetime.fromisoformat(incident['start_time'].replace('Z', '+00:00'))
            day_of_week = start_time.strftime('%A')
            hour = start_time.hour

            # Check day of week patterns
            time_patterns = self.patterns.get('time_patterns', {})
            day_pattern = time_patterns.get(day_of_week, {'count': 0, 'incidents': []})

            if day_pattern['count'] >= 3:  # Seen 3+ times on this day
                return {
                    'type': 'time_pattern',
                    'pattern': f"Incidents frequently occur on {day_of_week}",
                    'occurrences': day_pattern['count'] + 1,
                    'severity': 'medium',
                    'message': f"{day_pattern['count']} incidents have occurred on {day_of_week}",
                    'related_incidents': day_pattern['incidents'][-3:]
                }

            # Check hour patterns (e.g., always fails during peak hours)
            hour_key = f"hour_{hour:02d}"
            hour_pattern = time_patterns.get(hour_key, {'count': 0})

            if hour_pattern['count'] >= 5:  # Seen 5+ times at this hour
                return {
                    'type': 'time_pattern',
                    'pattern': f"Incidents frequently occur around {hour}:00",
                    'occurrences': hour_pattern['count'] + 1,
                    'severity': 'medium',
                    'message': f"{hour_pattern['count']} incidents have occurred around this time"
                }
        except Exception:
            pass

        return None

    def _check_deployment_pattern(self, incident: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check for deployment correlation patterns.

        Args:
            incident: Current incident

        Returns:
            Pattern if detected, None otherwise
        """
        # Check if incident mentions deployment
        keywords = self._extract_keywords(incident)
        deployment_keywords = ['deploy', 'deployment', 'release', 'rollout']

        has_deployment = any(dk in ' '.join(keywords) for dk in deployment_keywords)

        if not has_deployment:
            return None

        # Check affected services
        affected_services = incident.get('affected_services', [])

        deployment_patterns = self.patterns.get('deployment_correlations', {})

        for service in affected_services:
            pattern = deployment_patterns.get(service, {'count': 0, 'incidents': []})

            if pattern['count'] >= 2:  # Seen 2+ deployment issues with this service
                return {
                    'type': 'deployment_correlation',
                    'pattern': f"Deployments of {service} frequently cause incidents",
                    'occurrences': pattern['count'] + 1,
                    'severity': 'high',
                    'message': f"{pattern['count']} incidents after deploying {service}",
                    'related_incidents': pattern['incidents'][-3:]
                }

        return None

    def _check_team_pattern(self, incident: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check for team-related patterns.

        Args:
            incident: Current incident

        Returns:
            Pattern if detected, None otherwise
        """
        reported_by = incident.get('reported_by', '')

        if not reported_by:
            return None

        team_patterns = self.patterns.get('team_patterns', {})
        pattern = team_patterns.get(reported_by, {'count': 0, 'incidents': []})

        if pattern['count'] >= 3:  # Seen 3+ incidents from this team
            return {
                'type': 'team_pattern',
                'pattern': f"Team {reported_by} has frequent incidents",
                'occurrences': pattern['count'] + 1,
                'severity': 'low',
                'message': f"{pattern['count']} incidents reported by {reported_by}",
                'related_incidents': pattern['incidents'][-3:]
            }

        return None

    def _update_patterns(self, incident: Dict[str, Any]):
        """Update pattern database with new incident.

        Args:
            incident: Incident data
        """
        incident_id = incident.get('incident_id', 'unknown')

        # Update recurring root causes
        if 'root_cause_analysis' in incident:
            rca = incident['root_cause_analysis']
            root_causes = rca.get('root_causes', [])

            if root_causes:
                primary_rc = root_causes[0]
                rc_desc = primary_rc.get('description', '') or primary_rc.get('hypothesis', '')

                if rc_desc:
                    rc_keywords = self._tokenize(rc_desc)

                    # Find or create pattern
                    pattern_key = '_'.join(sorted(rc_keywords[:3]))  # Use top 3 keywords as key

                    if 'recurring_root_causes' not in self.patterns:
                        self.patterns['recurring_root_causes'] = {}

                    if pattern_key not in self.patterns['recurring_root_causes']:
                        self.patterns['recurring_root_causes'][pattern_key] = {
                            'description': rc_desc[:100],
                            'keywords': rc_keywords,
                            'count': 0,
                            'incidents': []
                        }

                    self.patterns['recurring_root_causes'][pattern_key]['count'] += 1
                    self.patterns['recurring_root_causes'][pattern_key]['incidents'].append(incident_id)

        # Update time patterns
        if 'start_time' in incident:
            try:
                start_time = datetime.fromisoformat(incident['start_time'].replace('Z', '+00:00'))
                day_of_week = start_time.strftime('%A')
                hour = start_time.hour

                if 'time_patterns' not in self.patterns:
                    self.patterns['time_patterns'] = {}

                # Day of week
                if day_of_week not in self.patterns['time_patterns']:
                    self.patterns['time_patterns'][day_of_week] = {'count': 0, 'incidents': []}

                self.patterns['time_patterns'][day_of_week]['count'] += 1
                self.patterns['time_patterns'][day_of_week]['incidents'].append(incident_id)

                # Hour of day
                hour_key = f"hour_{hour:02d}"
                if hour_key not in self.patterns['time_patterns']:
                    self.patterns['time_patterns'][hour_key] = {'count': 0, 'incidents': []}

                self.patterns['time_patterns'][hour_key]['count'] += 1
                self.patterns['time_patterns'][hour_key]['incidents'].append(incident_id)
            except Exception:
                pass

        # Update deployment patterns
        keywords = self._extract_keywords(incident)
        deployment_keywords = ['deploy', 'deployment', 'release', 'rollout']
        has_deployment = any(dk in ' '.join(keywords) for dk in deployment_keywords)

        if has_deployment:
            if 'deployment_correlations' not in self.patterns:
                self.patterns['deployment_correlations'] = {}

            for service in incident.get('affected_services', []):
                if service not in self.patterns['deployment_correlations']:
                    self.patterns['deployment_correlations'][service] = {'count': 0, 'incidents': []}

                self.patterns['deployment_correlations'][service]['count'] += 1
                self.patterns['deployment_correlations'][service]['incidents'].append(incident_id)

        # Update team patterns
        reported_by = incident.get('reported_by', '')
        if reported_by:
            if 'team_patterns' not in self.patterns:
                self.patterns['team_patterns'] = {}

            if reported_by not in self.patterns['team_patterns']:
                self.patterns['team_patterns'][reported_by] = {'count': 0, 'incidents': []}

            self.patterns['team_patterns'][reported_by]['count'] += 1
            self.patterns['team_patterns'][reported_by]['incidents'].append(incident_id)

        self._save_patterns()

    def _load_incidents(self) -> Dict[str, Any]:
        """Load incidents from storage."""
        if self.incidents_file.exists():
            try:
                with open(self.incidents_file, 'r') as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_incidents(self):
        """Save incidents to storage."""
        try:
            with open(self.incidents_file, 'w') as f:
                json.dump(self.incidents, f, indent=2)
        except Exception as e:
            print(f"Failed to save incidents: {e}")

    def _load_patterns(self) -> Dict[str, Any]:
        """Load patterns from storage."""
        if self.patterns_file.exists():
            try:
                with open(self.patterns_file, 'r') as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_patterns(self):
        """Save patterns to storage."""
        try:
            with open(self.patterns_file, 'w') as f:
                json.dump(self.patterns, f, indent=2)
        except Exception as e:
            print(f"Failed to save patterns: {e}")
