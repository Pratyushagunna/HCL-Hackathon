from datetime import datetime, timezone
from uuid import uuid4


def now():
    return datetime.now(timezone.utc).isoformat()


HISTORY = [
    {'ticket_id': 'INC-1042', 'title': 'VPN authentication failure', 'description': 'Password changed; VPN rejects cached credentials.', 'affected_service': 'VPN', 'category': 'Network & Connectivity', 'status': 'Resolved', 'assignment_group': 'Network Support', 'environment': 'Windows 11', 'created_at': '2026-01-01T09:00:00+00:00', 'resolved_at': '2026-01-01T09:30:00+00:00', 'resolution': 'Clear saved VPN credentials and sign in again.'},
    {'ticket_id': 'INC-0876', 'title': 'VPN cached password', 'description': 'Old password stored in VPN client.', 'affected_service': 'VPN', 'category': 'Network & Connectivity', 'status': 'Resolved', 'assignment_group': 'Network Support', 'environment': 'Windows 11', 'created_at': '2026-01-02T09:00:00+00:00', 'resolved_at': '2026-01-02T09:20:00+00:00', 'resolution': 'Reauthenticate with the new password and verify connectivity.'},
    {'ticket_id': 'INC-1201', 'title': 'Outlook not opening', 'description': 'Outlook crashes at startup.', 'affected_service': 'Email', 'category': 'Email & Collaboration', 'status': 'Resolved', 'assignment_group': 'Application Support', 'environment': 'Windows 11', 'created_at': '2026-01-03T09:00:00+00:00', 'resolved_at': '2026-01-03T09:40:00+00:00', 'resolution': 'Test Outlook in safe mode and review problematic add-ins.'},
]


def mock_analyze(ticket):
    text = (ticket['title'] + ' ' + ticket['description']).lower()
    vpn = ticket['affected_service'] == 'VPN' and any(x in text for x in ('password', 'credential', 'authentication')) and ticket['impact'] == 'Individual'
    matches = [dict(row, similarity_score=score) for row, score in zip(HISTORY[:2], (0.94, 0.91))] if vpn else []
    return {
        'ticket_id': 'DEMO-' + uuid4().hex[:8], 'created_at': ticket['created_at'], 'recommendation_at': now(), 'resolved_at': None,
        'category': 'Network & Connectivity' if vpn else 'Unclassified', 'subcategory': 'VPN Authentication' if vpn else 'Unknown',
        'priority': 'P3' if vpn else 'Needs review', 'confidence': 0.96 if vpn else 0.35,
        'similar_tickets': matches,
        'recommendation': ['Clear outdated saved VPN credentials.', 'Authenticate using the updated password.', 'Verify VPN connectivity.'] if vpn else [],
        'evidence': [{'source_id': row['ticket_id'], 'excerpt': row['resolution'], 'reason': 'Illustrative match for VPN credential problems.'} for row in matches],
        'requires_escalation': not vpn, 'fallback_reason': '' if vpn else 'Mock fixture has insufficient matching evidence. Confirm symptoms and escalate.',
    }
