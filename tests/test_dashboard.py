import json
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


def test_dashboard_denial_and_stale_approval(tmp_path):
    db = tmp_path / 'sandbox.db'
    app = Dashboard(db)
    app.start('TKT-101', 'mock')
    pending = wait_for(app, 'AWAITING_APPROVAL')['pending']
    with pytest.raises(ValueError):
        app.start('TKT-102', 'mock')
    with pytest.raises(ValueError):
        app.decide('stale', True)
    app.decide(pending['id'], False)
    wait_for(app, 'HUMAN_REJECTED')
    with pytest.raises(ValueError):
        app.decide(pending['id'], True)
    env = SandboxEnvironment(db)
    assert env.get_connection().execute('SELECT COUNT(*) FROM executed_actions').fetchone()[0] == 0
    env.close()


def test_dashboard_each_write_needs_separate_approval(tmp_path):
    app = Dashboard(tmp_path / 'sandbox.db')
    app.start('TKT-101', 'mock')
    first = wait_for(app, 'AWAITING_APPROVAL')['pending']['id']
    app.decide(first, True)
    end = time.monotonic() + 10
    while time.monotonic() < end:
        s = app.snapshot()
        if s['pending'] and s['pending']['id'] != first:
            break
        time.sleep(.01)
    assert s['pending']['id'] != first
    with pytest.raises(ValueError):
        app.decide(first, True)
    app.decide(s['pending']['id'], True)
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
