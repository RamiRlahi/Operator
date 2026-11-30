"""Loopback-only dashboard reusing the CLI provider, tools and agent loop."""
import copy
import json
import math
import os
from pathlib import Path
import secrets
import sqlite3
import threading
import time
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agent.checkpoint import ApprovalDecision
from agent.disclosure import run_notice
from agent.diagnostics import diagnose_mode
from agent.loop import AgentLoop
from agent.tools import ToolRegistry
from main import create_llm
from sandbox.environment import SandboxEnvironment

ROOT = Path(__file__).resolve().parent
ACTIVE_STATUSES = {'RUNNING', 'AWAITING_APPROVAL'}


def ready_state():
    return {'status': 'READY', 'mode': 'local', 'ticket': None, 'events': [], 'pending': None,
            'trajectory': None, 'approvals': [], 'error': None, 'stopping': False}


def mode_notices():
    """The AI notice for each model mode, shown before a run starts."""
    return {
        'local': run_notice(os.getenv('OLLAMA_MODEL', 'qwen3:8b') + ', local', True),
        'cloud': run_notice((os.getenv('BLOOMI_MODEL', '').strip() or 'not configured') + ', cloud', True),
        'mock': run_notice('scripted demo', False),
    }


def clean_text(value, limit):
    if value is None:
        return ''
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f'Use text of up to {limit} characters.')
    return ' '.join(value.split())


class Dashboard:
    def __init__(self, db_path=None):
        self.db_path = db_path
        self.lock = threading.RLock()
        self.event = threading.Event()
        self.stop_requested = threading.Event()
        self.decision = None
        self.stopped_by = ''
        self.tools = None
        self.state = ready_state()
        env = SandboxEnvironment(db_path)
        try:
            env.ensure_seeded()
        finally:
            env.close()

    def snapshot(self):
        with self.lock:
            result = copy.deepcopy(self.state)
            env = SandboxEnvironment(self.db_path)
            try:
                result['tickets'] = [dict(r) for r in env.get_connection().execute(
                    'SELECT ticket_id, subject, body, status FROM tickets ORDER BY ticket_id')]
                result['audit'] = env.audit_entries(limit=200)
                result['notices'] = mode_notices()
            finally:
                env.close()
            return result

    def reset(self):
        with self.lock:
            if self.state['status'] in ACTIVE_STATUSES:
                raise ValueError('Finish the current task before resetting the sandbox.')
            env = SandboxEnvironment(self.db_path)
            try:
                env.reset()
            finally:
                env.close()
            self.state = ready_state()
            return self.snapshot()

    def start(self, ticket, mode):
        if mode not in {'local', 'cloud', 'mock'}:
            raise ValueError('Unknown model mode.')
        with self.lock:
            if self.state['status'] in ACTIVE_STATUSES:
                raise ValueError('A task is already running.')
            if ticket not in {t['ticket_id'] for t in self.snapshot()['tickets']}:
                raise ValueError('Select an existing ticket.')
            self.stop_requested.clear()
            self.stopped_by, self.tools = '', None
            self.state = dict(ready_state(), status='RUNNING', mode=mode, ticket=ticket)
        threading.Thread(target=self.run, args=(ticket, mode), daemon=True).start()

    def approval(self, ticket_id, action_type, payload, idempotency_key, context=None):
        pending = dict(id=secrets.token_hex(16), ticket_id=ticket_id, action_type=action_type,
                       payload=payload, idempotency_key=idempotency_key, context=context)
        with self.lock:
            self.event.clear()
            self.decision = None
            if self.stop_requested.is_set():
                self.event.set()
            else:
                self.state.update(status='AWAITING_APPROVAL', pending=pending)
        self.event.wait(300)
        with self.lock:
            # A stop request overrides an approval that has not been used yet.
            if self.stop_requested.is_set():
                decision = ApprovalDecision(False, 'The run was stopped.', self.stopped_by)
            elif self.decision is None:
                decision = ApprovalDecision(False, 'No response within five minutes.', timed_out=True)
            else:
                decision = self.decision
            record = {key: value for key, value in pending.items() if key != 'context'}
            self.state['approvals'].append(dict(
                record, approved=decision.approved, approver=decision.approver, reason=decision.reason,
                timed_out=decision.timed_out, decided_at=datetime.now(timezone.utc).isoformat()))
            self.state.update(status='RUNNING', pending=None)
        return decision

    def decide(self, approval_id, approved, approver, reason=None):
        approver, reason = clean_text(approver, 80), clean_text(reason, 300)
        if not approver:
            raise ValueError('Enter your name before you decide.')
        with self.lock:
            pending = self.state['pending']
            if (type(approved) is not bool or not pending or pending['id'] != approval_id
                    or self.decision is not None):
                raise ValueError('Approval is invalid, expired or already answered.')
            default = 'Approved in dashboard.' if approved else 'Rejected in dashboard.'
            self.decision = ApprovalDecision(approved, reason or default, approver)
            self.event.set()

    def stop(self, name=None):
        """Stop before the next step. A name is optional, so it never delays a stop."""
        name = clean_text(name, 80)
        with self.lock:
            if self.state['status'] not in ACTIVE_STATUSES:
                raise ValueError('No task is running.')
            self.stopped_by = name
            self.stop_requested.set()  # Takes effect even if the log entry below fails.
            self.state['stopping'] = True
            ticket, run_id = self.state['ticket'], self.tools.run_id if self.tools else ''
        env = None
        try:
            env = SandboxEnvironment(self.db_path)
            env.record_audit('STOP_REQUESTED', run_id=run_id, ticket_id=ticket, approver=name)
        finally:
            self.event.set()  # Release a pending approval after the stop request is logged.
            if env:
                env.close()

    def run(self, ticket, mode):
        env = None
        try:
            llm = create_llm(use_live_api=mode == 'cloud', use_local=mode == 'local')
            max_steps = int(os.getenv('MAX_STEPS', '6' if mode == 'cloud' else '10'))
            budget = float(os.getenv('BUDGET_LIMIT_USD', '0.01' if mode == 'cloud' else '0.25'))
            if max_steps < 1 or not math.isfinite(budget) or budget <= 0:
                raise ValueError('Invalid attempt or cost limit.')
            env = SandboxEnvironment(self.db_path)
            tools = ToolRegistry(env, checkpoint_handler=self.approval, target_ticket_id=ticket)
            self.tools = tools
            execute = tools.execute
            def observed(call):
                with self.lock:
                    self.state['events'].append({'tool': call.name, 'arguments': call.arguments,
                                                 'output': None, 'error': None})
                    index = len(self.state['events']) - 1
                result = execute(call)
                with self.lock:
                    self.state['events'][index].update(output=result.output, error=result.error_type)
                return result
            tools.execute = observed
            trajectory = AgentLoop(llm, tools, max_steps=max_steps, max_budget_usd=budget,
                                   should_stop=self.stop_requested.is_set).run(
                task_id=f'WEB-{ticket}-{time.time_ns()}',
                prompt=f'Please inspect, triage, and resolve customer support ticket {ticket}.')
            with self.lock:
                self.state.update(status=trajectory.status, trajectory=trajectory.model_dump(), pending=None,
                                  stopping=False)
        except (Exception, SystemExit) as exc:
            with self.lock:
                # Never return raw provider errors or credentials to the browser.
                guidance = {
                    'local': 'Check that Ollama is running and the configured model is installed.',
                    'cloud': 'Check the cloud provider configuration in .env.',
                    'mock': 'Check the local dashboard configuration.',
                }[mode]
                self.state.update(status='FAILED', error=f'{type(exc).__name__}: {guidance}', pending=None,
                                  stopping=False)
        finally:
            if env:
                env.close()


def make_server(port=8765, dashboard=None):
    app = dashboard or Dashboard()
    token = secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def respond(self, code, body, content_type='application/json'):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(data)

        def trusted_host(self):
            return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'

        def do_GET(self):
            if not self.trusted_host():
                return self.respond(403, {'error': 'Invalid host.'})
            if self.path == '/':
                html = (ROOT / 'dashboard.html').read_text(encoding='utf-8').replace('__SESSION_TOKEN__', token)
                return self.respond(200, html.encode(), 'text/html; charset=utf-8')
            if self.path == '/api/state' and self.headers.get('X-Session-Token') == token:
                return self.respond(200, app.snapshot())
            self.respond(404, {'error': 'Not found.'})

        def do_POST(self):
            origin = f'http://127.0.0.1:{self.server.server_port}'
            if (not self.trusted_host() or self.headers.get('X-Session-Token') != token
                    or self.headers.get('Origin') not in {None, origin}
                    or self.headers.get('Content-Type') != 'application/json'):
                return self.respond(403, {'error': 'Invalid session or origin.'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 4096:
                    raise ValueError('Invalid request size.')
                data = json.loads(self.rfile.read(length))
                if self.path == '/api/run':
                    app.start(data['ticket'], data['mode'])
                elif self.path == '/api/diagnose':
                    return self.respond(200, diagnose_mode(data['mode']))
                elif self.path == '/api/decision':
                    app.decide(data['id'], data['approved'], data.get('approver'), data.get('reason'))
                elif self.path == '/api/stop':
                    app.stop(data.get('name'))
                elif self.path == '/api/reset':
                    if not isinstance(data, dict) or data.get('confirmed') is not True:
                        raise ValueError('Confirm the sandbox reset first.')
                    return self.respond(200, app.reset())
                else:
                    return self.respond(404, {'error': 'Not found.'})
                self.respond(200, {'ok': True})
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                self.respond(400, {'error': str(exc)})
            except sqlite3.Error:
                self.respond(500, {'error': 'The database could not be updated. Check the run status, then try again.'})
    return ThreadingHTTPServer(('127.0.0.1', port), Handler)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    server = make_server()
    url = f'http://127.0.0.1:{server.server_port}'
    print(f'The Operator dashboard: {url}\nKeep this window open. Ctrl+C stops the dashboard.', flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
