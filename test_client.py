from api_client import APIClient
from mock_data import now


def ticket(service='VPN', title='VPN authentication failed'):
    return {'title': title, 'description': 'Changed password yesterday', 'affected_service': service, 'impact': 'Individual', 'urgency': 'Medium', 'environment': 'Windows 11', 'created_at': now()}


def test_vpn():
    result = APIClient().analyze_ticket(ticket())
    assert result['category'] == 'Network & Connectivity'
    assert result['evidence'] and result['recommendation']
    assert not result['requires_escalation']


def test_fallback():
    result = APIClient().analyze_ticket(ticket('Other', 'Unknown problem'))
    assert result['requires_escalation']
    assert not result['recommendation']


def test_history_and_feedback():
    client = APIClient()
    assert len(client.get_history()) == 3
    assert client.save_feedback({'decision': 'Useful'})['saved']
