from streamlit.testing.v1 import AppTest


def test_ticket_flow():
    at = AppTest.from_file('app.py').run()
    at.sidebar.radio[1].set_value('Analyze Ticket').run()
    next(w for w in at.text_input if w.label == 'Ticket title').set_value('VPN authentication failure')
    next(w for w in at.text_area if w.label == 'Description').set_value('Changed password yesterday')
    next(w for w in at.button if w.label == 'Analyze Ticket').click().run()
    assert not at.exception
    assert any(m.value == 'P3' for m in at.metric)
    next(w for w in at.button if w.label == 'Save feedback').click().run()
    assert not at.exception
    assert any('Feedback saved' in w.value for w in at.success)
