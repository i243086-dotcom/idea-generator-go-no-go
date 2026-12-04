"""Actual gateway-pod -> profile HTTP/database subset smoke; no orchestration invoked."""
import subprocess

REMOTE = r"""
import json, os, secrets, urllib.request, urllib.error
base = 'http://profile:8000'
internal = os.environ['INTERNAL_SERVICE_TOKEN']

def call(path, method='GET', body=None, extra=None, expected=200):
    headers = {'X-Internal-Token': internal, **(extra or {})}
    if body is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None, headers=headers, method=method)
    try:
        response = urllib.request.urlopen(req, timeout=5)
    except urllib.error.HTTPError as error:
        assert error.code == expected, (path, error.code, expected)
        return json.loads(error.read())
    assert response.status == expected, (path, response.status, expected)
    return json.loads(response.read())

assert call('/ready')['status'] == 'ready'
credentials = {'email': 'k8s-qa-' + secrets.token_hex(8) + '@example.com', 'password': secrets.token_urlsafe(24)}
user = call('/internal/auth/register', 'POST', credentials, expected=201)['user_id']
call('/internal/auth/register', 'POST', credentials, expected=409)
session = call('/internal/auth/login', 'POST', credentials)
assert call('/internal/auth/verify', 'POST', {'access_token': session['access_token']})['user_id'] == user
profile = {'skills':['python'], 'hours_per_week':10, 'weeks_available':12, 'team_size':2, 'compute':'laptop', 'goal':'course_project', 'interests':['education'], 'expected_version':0}
assert call('/internal/profiles/' + user, 'PUT', profile)['profile_version'] == 1
profile['expected_version'] = 1
profile['hours_per_week'] = 12
assert call('/internal/profiles/' + user, 'PUT', profile)['profile_version'] == 2
call('/internal/profiles/' + user, 'PUT', profile, expected=409)
request = {'user_id':user, 'idea_text':'Synthetic P1 Kubernetes persistence probe; no model/evidence workflow', 'profile_version':2}
key = {'Idempotency-Key':secrets.token_hex(16)}
run = call('/internal/runs', 'POST', request, key, 201)
assert call('/internal/runs', 'POST', request, key)['run_id'] == run['run_id']
call('/internal/runs/' + run['run_id'] + '?user_id=u_other', expected=404)
assert call('/internal/runs/' + run['run_id'] + '?user_id=' + user, 'PATCH', {'expected_state':'queued','state':'cancelled'})['state'] == 'cancelled'
print('PASS: actual K8s profile readiness, registration/duplicate/login/verify, profile v1/v2/conflict, transactional run/replay/ownership/cancellation through gateway-pod HTTP. No orchestrator or verdict integration claimed; secrets withheld.')
"""
subprocess.run(["kubectl", "--context", "kind-idea-p1", "-n", "idea-validator", "exec", "-i", "deploy/gateway", "--", "python", "-"], input=REMOTE, text=True, check=True)
