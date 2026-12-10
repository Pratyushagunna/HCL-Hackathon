import requests
from mock_data import HISTORY, mock_analyze


class APIClient:
    def __init__(self, mode='Mock', base_url='http://localhost:8000'):
        self.mode = mode
        self.base_url = base_url.rstrip('/')

    def _request(self, method, path, payload=None):
        response = requests.request(method, self.base_url + path, json=payload, timeout=45)
        response.raise_for_status()
        return response.json()

    def analyze_ticket(self, ticket):
        result = mock_analyze(ticket) if self.mode == 'Mock' else self._request('POST', '/analyze', ticket)
        required = {'ticket_id', 'created_at', 'recommendation_at', 'resolved_at', 'category', 'subcategory', 'priority', 'confidence', 'similar_tickets', 'recommendation', 'evidence', 'requires_escalation', 'fallback_reason'}
        if not isinstance(result, dict) or not required <= result.keys():
            raise ValueError('Invalid analysis response: missing required fields.')
        if not isinstance(result['confidence'], (int, float)) or not 0 <= result['confidence'] <= 1:
            raise ValueError('Confidence must be between 0 and 1.')
        for key in ('similar_tickets', 'recommendation', 'evidence'):
            if not isinstance(result[key], list):
                raise ValueError(f'{key} must be a list.')
        return result

    def get_history(self):
        return HISTORY if self.mode == 'Mock' else self._request('GET', '/tickets')

    def save_feedback(self, payload):
        return {'saved': True} if self.mode == 'Mock' else self._request('POST', '/feedback', payload)

    def get_audit(self):
        return self._request('GET', '/audit')

    def get_metrics(self):
        return self._request('GET', '/metrics')
