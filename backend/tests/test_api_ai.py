from types import SimpleNamespace
import httpx
from groq import APIError
from fastapi.testclient import TestClient
from app.main import app, get_db
from app.ai import execute_tool, chat, initial_tool_choice, compact_for_llm, format_inr
from app.finance import revenue
from app.models import UserSession
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
import hashlib


def test_workspace_logins_have_independent_sessions(db, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(app) as client:
            first = client.post('/api/demo-login/owner').json()['token']
            second = client.post('/api/demo-login/owner').json()['token']
            assert first != second
            for token in (first, second):
                assert client.get('/api/applications/1', headers={'Authorization': f'Bearer {token}'}).status_code == 200
            expired = db.scalar(select(UserSession).where(UserSession.token_hash == hashlib.sha256(first.encode()).hexdigest()))
            expired.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            db.commit()
            assert client.get('/api/applications/1', headers={'Authorization': f'Bearer {first}'}).status_code == 401
            assert client.get('/api/applications/1', headers={'Authorization': f'Bearer {second}'}).status_code == 200
            lender = client.post('/api/demo-login/lender').json()['token']
            assert client.get('/api/applications/1/revenue', headers={'Authorization': f'Bearer {lender}'}).status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_role_consent_and_revocation(db):
    app.dependency_overrides[get_db] = lambda: db
    client = TestClient(app)
    owner = {"Authorization":"Bearer owner-token"}
    lender = {"Authorization":"Bearer lender-token"}
    try:
        assert client.get('/api/applications/1/revenue',headers=owner).status_code == 200
        assert client.get('/api/applications/1/revenue',headers=lender).status_code == 403
        assert client.put('/api/applications/1/permissions/revenue',headers=lender,json={"granted":True}).status_code == 403
        assert client.put('/api/applications/1/permissions/revenue',headers=owner,json={"granted":True}).status_code == 200
        response = client.get('/api/applications/1/revenue',headers=lender)
        assert response.status_code == 200 and 'customer_revenue' not in response.json()
        assert 'largest_customer_reductions' not in response.json()['declines'][0]
        assert client.put('/api/applications/1/permissions/revenue',headers=owner,json={"granted":False}).status_code == 200
        assert client.get('/api/applications/1/revenue',headers=lender).status_code == 403
        assert client.post('/api/applications/1/requests',headers=lender,json={"category":"revenue","message":"Please share revenue"}).status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_ai_tool_permission_and_failures(db, monkeypatch):
    assert execute_tool(db,1,'calculate_emi',{},set())['emi'] == '100100.01'
    try:
        execute_tool(db,1,'get_existing_debt',{},set())
        assert False
    except PermissionError:
        pass
    monkeypatch.delenv('GROQ_API_KEY',raising=False)
    from fastapi import HTTPException
    try:
        chat(db,1,'lender','How much debt?',set())
        assert False
    except HTTPException as exc:
        assert exc.status_code == 503
    monkeypatch.setenv('GROQ_API_KEY','test-key')
    class BrokenCompletion:
        def create(self, **kwargs):
            raise APIError('service failed', request=httpx.Request('POST','https://api.groq.com'), body=None)
    monkeypatch.setattr('app.ai.Groq', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=BrokenCompletion())))
    try:
        chat(db,1,'owner','Revenue?',{'revenue'})
        assert False
    except HTTPException as exc:
        assert exc.status_code == 503


def test_operations_access(db):
    app.dependency_overrides[get_db] = lambda: db
    client = TestClient(app)
    owner = {"Authorization":"Bearer owner-token"}
    lender = {"Authorization":"Bearer lender-token"}
    try:
        response = client.get('/api/applications/1/operations',headers=lender)
        assert response.json() == {}
        response = client.get('/api/applications/1/operations',headers=owner)
        assert response.json()['expenses'] and response.json()['suppliers']
        client.put('/api/applications/1/permissions/expenses',headers=owner,json={"granted":True})
        response = client.get('/api/applications/1/operations',headers=lender)
        assert 'expenses' in response.json() and 'suppliers' not in response.json()
        assert response.headers['cache-control'] == 'no-store'
    finally:
        app.dependency_overrides.clear()


def test_groq_tool_round_trip_is_grounded(db, monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','test-key')
    calls = []
    class FakeCompletions:
        def create(self, **kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                tool = SimpleNamespace(id='call_1', function=SimpleNamespace(name='get_existing_debt', arguments='{}'))
                message = SimpleNamespace(content=None, tool_calls=[tool], model_dump=lambda **_: {'role':'assistant','tool_calls':[{'id':'call_1','type':'function','function':{'name':'get_existing_debt','arguments':'{}'}}]})
            else:
                message = SimpleNamespace(content='The verified debt is shown in the tool result.', tool_calls=[])
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])
    monkeypatch.setattr('app.ai.Groq', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions())))
    result = chat(db,1,'lender','How much debt?',{'existing_debt'})
    assert result['verified_results'][0]['result']['remaining_principal'] == '1480000.00'
    assert calls[0]['tool_choice'] == 'required'
    assert 'get_customer_details' not in [x['function']['name'] for x in calls[0]['tools']]
    assert calls[1]['messages'][-1]['role'] == 'tool'


def test_revenue_question_uses_sales_data_and_respects_sharing(db, monkeypatch):
    assert initial_tool_choice('Is revenue stable?', {'revenue'}) == {'type':'function','function':{'name':'get_revenue_trend'}}
    assert initial_tool_choice('How is cash flow?', {'cash_flow'}) == 'required'
    monkeypatch.delenv('GROQ_API_KEY', raising=False)
    result = chat(db,1,'lender','Is revenue stable?',set())
    assert 'not been shared' in result['answer']
    assert result['verified_results'] == []


def test_revenue_llm_context_keeps_exact_inr_and_short_sources(db):
    source = revenue(db,1)
    compact = compact_for_llm('get_revenue_trend', source)
    assert format_inr('6150140.50') == '₹61,50,140.50'
    assert compact['total'] == '₹6,55,78,062.50'
    assert compact['monthly'][-2]['amount'] == '₹61,50,140.50'
    assert len(compact['monthly'][-2]['source_examples']) <= 2
    assert len(source['monthly'][-2]['sources']) > 2
    assert 'customer_revenue' not in compact
