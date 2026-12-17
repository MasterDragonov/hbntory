"""Lists every route and what an ANONYMOUS visitor gets.
Run on your Mac from the repo root, venv active, .env loaded, Docker up:
    python scripts/audit_routes.py"""
import re
import sys

sys.path.insert(0, "backoffice")
from app import app  # noqa: E402

PUBLIC_BY_DESIGN = ("/login", "/logout")
client = app.test_client()
bad = 0
print(f"{'METHOD':7} {'PATH':34} {'ANON':6} VERDICT")
for rule in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
    if rule.endpoint == "static":
        continue
    path = re.sub(r"<[^>]+>", "1", rule.rule)      # /admin/users/<int:user_id>/edit -> /admin/users/1/edit
    for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
        status = client.open(path, method=method).status_code
        if rule.rule in PUBLIC_BY_DESIGN:
            verdict = "public by design"
        elif status in (301, 302, 401, 403):
            verdict = "protected"
        else:
            verdict = "REACHABLE WITHOUT LOGIN: is that intended?"
            bad += 1
        print(f"{method:7} {rule.rule:34} {status:<6} {verdict}")
print(f"\n{bad} unexpected public route(s)")
sys.exit(1 if bad else 0)
