"""Actual project-only Kubernetes policy/role probes. Run from repository root; no secrets printed.
Output .runtime/p2/kube-networkpolicy.json. Cache flags are explicit; separate TCP probe proves current egress.
"""

import json
import subprocess
from pathlib import Path

prefix = ["kubectl", "--context", "kind-idea-p1", "-n", "idea-validator", "exec"]
reports = []


def run(app, code, allowed, label):
    r = subprocess.run(
        prefix + ["deploy/" + app, "--", "python", "-c", code],
        capture_output=True,
        text=True,
        timeout=45,
    )
    passed = (
        (r.returncode == 0)
        if allowed
        else (r.returncode != 0 and "timed out" in (r.stdout + r.stderr).lower())
    )
    reports.append(
        {
            "test": label,
            "passed": passed,
            "exit_code": r.returncode,
            "output": r.stdout.strip(),
            "error": r.stderr.strip(),
        }
    )
    print(label, passed, flush=True)
    assert passed, reports[-1]


try:
    code = "import os,json,urllib.request;body={'source':'hackernews','operation':'hn_item','parameters':{'id':8863},'run_id':'policy_p2_real_hn','step_id':100};r=urllib.request.Request('http://127.0.0.1:8000/fetch',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','X-Internal-Token':os.environ['INTERNAL_SERVICE_TOKEN']});response=urllib.request.urlopen(r,timeout=30);d=json.load(response);assert d['data']['id']==8863;print(json.dumps({'http':response.status,'source':d['source'],'cache_hit':d['cache_hit'],'external_source_data_id':d['data']['id']}))"
    run(
        "tools",
        "import socket;s=socket.create_connection(('hacker-news.firebaseio.com',443),timeout=5);print('Actual permitted-source TCP connection established');s.close()",
        True,
        "M5 current external TCP to permitted source allowed",
    )
    run("tools", code, True, "M5 real allow-listed HackerNews fetch succeeds (cache flag explicit)")
    negative = "import socket;addresses=socket.getaddrinfo('hacker-news.firebaseio.com',443,socket.AF_INET,socket.SOCK_STREAM);socket.create_connection(addresses[0][4],timeout=4);print('UNEXPECTED direct internet connection')"
    for app in ["scouts", "kb", "profile"]:
        run(app, negative, False, app + " direct access to same external source denied")
    run(
        "orchestrator",
        "import urllib.request;print(urllib.request.urlopen('http://kb:8000/health',timeout=5).status)",
        True,
        "M3 internal KB communication allowed",
    )
    run(
        "scouts",
        "import urllib.request;print(urllib.request.urlopen('http://tools:8000/health',timeout=5).status)",
        True,
        "M4 internal M5 communication allowed",
    )
    role = "import os,psycopg;from sqlalchemy.engine import make_url;url=make_url(os.environ['KB_DATABASE_URL']).set(drivername='postgresql');db=psycopg.connect(url.render_as_string(hide_password=False));print('KB cards',db.execute('SELECT count(*) FROM kb.cards').fetchone()[0]);\ntry: db.execute('SELECT count(*) FROM public.users');raise RuntimeError('UNEXPECTED M2 read access')\nexcept psycopg.errors.InsufficientPrivilege:print('PASS: KB runtime denied M2 users table')"
    run("kb", role, True, "KB runtime role cannot read M2 users")
finally:
    Path(".runtime/p2/kube-networkpolicy.json").write_text(json.dumps(reports, indent=2))
