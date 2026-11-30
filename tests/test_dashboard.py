import json
import re
import threading
import time
import urllib.request
import urllib.error
import pytest
from dashboard import Dashboard, make_server
from sandbox.environment import SandboxEnvironment


def wait_for(app, status):
    end = time.monotonic() + 10
    while time.monotonic() < end:
        snapshot = app.snapshot()
        if snapshot['status'] == status:
            return snapshot
        time.sleep(.01)
    raise AssertionError(app.snapshot())


@pytest.mark.parametrize(('mode', 'guidance'), [
    ('local', 'Check that Ollama is running'),
    ('cloud', 'Check the cloud provider configuration in .env'),
    ('mock', 'Check the local dashboard configuration'),
])
def test_dashboard_failure_guidance_matches_mode_without_exposing_error(
        tmp_path, monkeypatch, mode, guidance):
    import dashboard

    def fail_to_create_llm(**kwargs):
        raise RuntimeError('sensitive provider details')

    monkeypatch.setattr(dashboard, 'create_llm', fail_to_create_llm)
    app = Dashboard(tmp_path / 'sandbox.db')
    app.start('TKT-101', mode)

    result = wait_for(app, 'FAILED')
    assert guidance in result['error']
    assert 'sensitive provider details' not in result['error']


def test_dashboard_denial_and_stale_approval(tmp_path):
    db = tmp_path / 'sandbox.db'
    app = Dashboard(db)
    app.start('TKT-101', 'mock')
    pending = wait_for(app, 'AWAITING_APPROVAL')['pending']
    with pytest.raises(ValueError):
        app.start('TKT-102', 'mock')
    with pytest.raises(ValueError, match='Finish the current task'):
        app.reset()
    with pytest.raises(ValueError):
        app.decide('stale', True, 'Sam')
    app.decide(pending['id'], False, 'Sam')
    wait_for(app, 'HUMAN_REJECTED')
    with pytest.raises(ValueError):
        app.decide(pending['id'], True, 'Sam')
    env = SandboxEnvironment(db)
    assert env.get_connection().execute('SELECT COUNT(*) FROM executed_actions').fetchone()[0] == 0
    env.close()


def test_dashboard_each_write_needs_separate_approval(tmp_path):
    app = Dashboard(tmp_path / 'sandbox.db')
    app.start('TKT-101', 'mock')
    first = wait_for(app, 'AWAITING_APPROVAL')['pending']['id']
    app.decide(first, True, 'Sam')
    end = time.monotonic() + 10
    while time.monotonic() < end:
        s = app.snapshot()
        if s['pending'] and s['pending']['id'] != first:
            break
        time.sleep(.01)
    assert s['pending']['id'] != first
    with pytest.raises(ValueError):
        app.decide(first, True, 'Sam')
    app.decide(s['pending']['id'], True, 'Sam')
    s = wait_for(app, 'SUCCESS')
    assert len(s['approvals']) == 2
    assert s['trajectory']['model_attempts'] == 6


def test_dashboard_blocks_cross_origin_and_unauthenticated_requests(tmp_path):
    server = make_server(0, Dashboard(tmp_path / 'sandbox.db'))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        for headers in ({}, {'Origin': 'https://untrusted.example', 'X-Session-Token': 'fake'}):
            req = urllib.request.Request(base+'/api/run', data=json.dumps({'ticket':'TKT-101','mode':'mock'}).encode(), headers={'Content-Type':'application/json', **headers})
            with pytest.raises(urllib.error.HTTPError) as err:
                urllib.request.urlopen(req)
            assert err.value.code == 403
    finally:
        server.shutdown()
        server.server_close()


def test_dashboard_model_diagnostics_endpoint(tmp_path):
    server = make_server(0, Dashboard(tmp_path / 'sandbox.db'))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        with urllib.request.urlopen(base, timeout=5) as response:
            html = response.read().decode()
        assert 'Check model setup' in html
        token = re.search(r"const sessionToken='([^']+)'", html).group(1)
        request = urllib.request.Request(
            base + '/api/diagnose',
            data=json.dumps({'mode': 'mock'}).encode(),
            headers={'Content-Type': 'application/json', 'X-Session-Token': token})
        with urllib.request.urlopen(request, timeout=5) as response:
            report = json.load(response)
        assert report['mode'] == 'mock'
        assert report['status'] == 'ready'
    finally:
        server.shutdown()
        server.server_close()


def test_dashboard_reset_restores_order_ticket_and_run(tmp_path):
    db = tmp_path / 'sandbox.db'
    app = Dashboard(db)
    app.start('TKT-103', 'mock')
    first_approval = wait_for(app, 'AWAITING_APPROVAL')['pending']
    assert first_approval['action_type'] == 'CANCEL_ORDER'
    app.decide(first_approval['id'], True, 'Sam')
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        second_approval = app.snapshot()['pending']
        if second_approval and second_approval['id'] != first_approval['id']:
            break
        time.sleep(.01)
    else:
        pytest.fail('Ticket status approval did not appear.')
    app.decide(second_approval['id'], True, 'Sam')
    wait_for(app, 'SUCCESS')

    def order_status():
        env = SandboxEnvironment(db)
        try:
            row = env.get_connection().execute(
                "SELECT c.orders FROM customers c JOIN tickets t ON c.customer_id = t.customer_id "
                "WHERE t.ticket_id = 'TKT-103'"
            ).fetchone()
            orders = json.loads(row['orders'])
            count = env.get_connection().execute('SELECT COUNT(*) FROM executed_actions').fetchone()[0]
            return next(order['status'] for order in orders if order['order_id'] == 'ORD-502'), count
        finally:
            env.close()

    assert order_status() == ('CANCELLED', 1)
    server = make_server(0, app)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        with urllib.request.urlopen(base, timeout=5) as response:
            html = response.read().decode()
        assert 'Reset sandbox</button>' in html
        token = re.search(r"const sessionToken='([^']+)'", html).group(1)

        def reset(confirmed):
            request = urllib.request.Request(base + '/api/reset',
                                             data=json.dumps({'confirmed': confirmed}).encode(),
                                             headers={'Content-Type': 'application/json',
                                                      'X-Session-Token': token})
            with urllib.request.urlopen(request, timeout=5) as response:
                return json.load(response)

        with pytest.raises(urllib.error.HTTPError) as err:
            reset(False)
        assert err.value.code == 400
        assert order_status() == ('CANCELLED', 1)
        baseline = reset(True)
        assert baseline['status'] == 'READY'
        assert baseline['events'] == baseline['approvals'] == []
        assert baseline['trajectory'] is None
        assert next(t['status'] for t in baseline['tickets'] if t['ticket_id'] == 'TKT-103') == 'OPEN'
        assert order_status() == ('PROCESSING', 0)
    finally:
        server.shutdown()
        server.server_close()
