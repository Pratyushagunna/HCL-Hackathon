import json
import pandas as pd
import requests
import streamlit as st
from api_client import APIClient
from mock_data import now

st.set_page_config(page_title='AlgoNova', page_icon='🎫', layout='wide')
st.title('AlgoNova | Intelligent IT Service Desk')
mode = st.sidebar.radio('Connection mode', ['Mock', 'Live API'])
base_url = st.sidebar.text_input('Backend URL', 'http://localhost:8000', disabled=mode == 'Mock')
page = st.sidebar.radio('Navigation', ['Dashboard', 'Analyze Ticket', 'Ticket History', 'Audit Logs'])
client = APIClient(mode, base_url)
if 'records' not in st.session_state:
    st.session_state.records = {}
if 'active' not in st.session_state:
    st.session_state.active = {}
connection = (mode, base_url if mode != 'Mock' else '')
records = st.session_state.records.setdefault(connection, [])
if mode == 'Mock':
    st.info('MOCK MODE — synthetic examples only; no real AI or measured performance.')


def show_result(record):
    result = record['result']
    st.subheader('Classification')
    a, b, c = st.columns(3)
    a.metric('Category', result['category'])
    b.metric('Subcategory', result['subcategory'])
    c.metric('Priority', result['priority'])
    st.progress(float(result['confidence']), text=f"Classification confidence: {result['confidence']:.0%}")
    st.subheader('Similar historical tickets')
    if not result['similar_tickets']:
        st.info('No matching cases returned.')
    for row in result['similar_tickets']:
        with st.expander(f"{row['ticket_id']} | {row['title']} | {row['similarity_score']:.0%} similarity"):
            st.write(row.get('description', ''))
            st.write('Historical resolution:', row.get('resolution', 'Not supplied'))
    st.subheader('Recommended resolution')
    if result['requires_escalation'] or not result['evidence'] or not result['recommendation']:
        st.warning(result.get('fallback_reason') or 'Insufficient evidence. Human review required.')
    else:
        for i, step in enumerate(result['recommendation'], 1):
            st.write(f'{i}. {step}')
    st.subheader('Supporting evidence')
    for evidence in result['evidence']:
        st.text(evidence['source_id'])
        st.text(evidence['excerpt'])
        st.text(evidence['reason'])
    st.subheader('Analyst feedback')
    ticket_id = result['ticket_id']
    with st.form(f'feedback_{ticket_id}'):
        decision = st.radio('Decision', ['Useful', 'Incorrect', 'Unresolved', 'Escalate'])
        comment = st.text_area('Comment (optional)')
        verified = st.checkbox('I independently verified that this ticket is resolved', disabled=record.get('feedback', {}).get('resolved_at') is not None)
        submitted = st.form_submit_button('Save feedback')
    if submitted:
        previous = record.get('feedback', {}).get('resolved_at')
        if verified and decision != 'Useful':
            st.error('Select Useful to record a verified resolution.')
        else:
            payload = {'ticket_id': ticket_id, 'decision': decision, 'comment': comment, 'reviewed_at': now(), 'resolved_at': previous or (now() if verified else None)}
            ack = client.save_feedback(payload)
            if ack.get('saved') is not True:
                raise ValueError('Backend did not confirm feedback was saved.')
            record['feedback'] = payload
            st.success('Feedback saved.' if mode != 'Mock' else 'Feedback saved in this demo session.')
    if record.get('feedback'):
        st.caption('Last decision: ' + record['feedback']['decision'])


def dashboard():
    st.header('Performance dashboard')
    if mode == 'Mock':
        durations = [(pd.Timestamp(r['feedback']['resolved_at']) - pd.Timestamp(r['result']['created_at'])).total_seconds()/60 for r in records if r.get('feedback', {}).get('resolved_at')]
        metrics = {'total_tickets': len(records), 'resolved_tickets': len(durations), 'manual_mttr_minutes': 30.0, 'assisted_mttr_minutes': sum(durations)/len(durations) if durations else None}
        st.caption('Manual baseline = assumed 30 minutes; assisted times are demo-session timings, not comparable business results.')
    else:
        metrics = client.get_metrics()
    manual, assisted = metrics['manual_mttr_minutes'], metrics['assisted_mttr_minutes']
    a,b,c = st.columns(3)
    a.metric('Analyzed tickets', metrics['total_tickets'])
    b.metric('Resolved tickets', metrics['resolved_tickets'])
    c.metric('Assisted MTTR', f'{assisted:.2f} min' if assisted is not None else 'N/A')
    if manual is not None and assisted is not None and manual > 0:
        st.metric('MTTR reduction (demo)' if mode == 'Mock' else 'MTTR reduction', f'{(manual-assisted)/manual:.1%}')
        st.bar_chart(pd.DataFrame({'Minutes': [manual, assisted]}, index=['Manual', 'AI-assisted']))
    else:
        st.info('Comparable manual and resolved-ticket assisted timings are needed.')


def history():
    st.header('Historical tickets')
    rows = client.get_history()
    if not rows:
        st.info('No historical tickets available.')
        return
    df = pd.DataFrame(rows)
    query = st.text_input('Search ticket ID, title or description').strip()
    if query:
        mask = pd.Series(False, index=df.index)
        for col in ['ticket_id', 'title', 'description']:
            if col in df:
                mask |= df[col].astype(str).str.contains(query, case=False, regex=False)
        df = df[mask]
    for col in ['affected_service', 'category', 'status', 'assignment_group', 'environment']:
        if col in df:
            options = sorted(df[col].dropna().astype(str).unique().tolist())
            selected = st.selectbox(col.replace('_', ' ').title(), ['All'] + options, key=f'filter_{col}')
            if selected != 'All':
                df = df[df[col].astype(str) == selected]
    if 'created_at' in df:
        date_range = st.date_input('Creation date range (optional)', value=[])
        if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
            dates = pd.to_datetime(df['created_at'], utc=True, errors='coerce').dt.date
            df = df[(dates >= date_range[0]) & (dates <= date_range[1])]
    st.dataframe(df, hide_index=True, use_container_width=True)


try:
    if page == 'Dashboard':
        dashboard()
    elif page == 'Analyze Ticket':
        st.header('Analyze a new ticket')
        with st.form('ticket_form'):
            title = st.text_input('Ticket title')
            description = st.text_area('Description')
            service = st.selectbox('Affected service', ['VPN', 'Email', 'Wi-Fi', 'Hardware', 'Applications', 'Other'])
            impact = st.selectbox('Impact', ['Individual', 'Team', 'Organization'])
            urgency = st.selectbox('Urgency', ['Low', 'Medium', 'High'], index=1)
            environment = st.text_input('Environment', 'Windows 11')
            submitted = st.form_submit_button('Analyze Ticket')
        if submitted:
            st.session_state.active.pop(connection, None)
            if not title.strip() or not description.strip():
                st.error('Enter both title and description.')
            else:
                ticket = {'title': title.strip(), 'description': description.strip(), 'affected_service': service, 'impact': impact, 'urgency': urgency, 'environment': environment, 'created_at': now()}
                with st.spinner('Analyzing ticket...'):
                    result = client.analyze_ticket(ticket)
                record = {'input': ticket, 'result': result, 'feedback': {}}
                records.append(record)
                st.session_state.active[connection] = record
        if connection in st.session_state.active:
            show_result(st.session_state.active[connection])
    elif page == 'Ticket History':
        history()
    else:
        st.header('Audit logs')
        audit = records if mode == 'Mock' else client.get_audit()
        st.json(audit)
        st.download_button('Download audit JSON', json.dumps(audit, indent=2), 'audit.json', 'application/json')
except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
    st.error('Unable to complete the request. Check the backend connection or response format.')
    if mode == 'Mock':
        st.caption(str(exc))
