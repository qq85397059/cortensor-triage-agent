from app import classify_issue, estimate_effort, suggest_owner, triage_offline, render_brief

def test_classify_p0_auth():
    assert classify_issue("App crash on login", "cannot login, password token") == "P0 auth"

def test_classify_billing():
    assert classify_issue("Payment failed, charged twice", "invoice refund") == "P0 billing"

def test_effort_and_owner():
    assert estimate_effort("Add support for dark mode").startswith("M")
    assert suggest_owner("api") == "@api-team"
    assert suggest_owner("unknown") == "@triage-oncall"

def test_triage_sorts_p0_first():
    rows = triage_offline([
        {"title": "Docs example confusing", "body": "readme", "age_days": 9},
        {"title": "Security vulnerability in session token", "body": "auth", "age_days": 0},
    ])
    assert rows[0]["priority"] == "P0"
    assert "TriageMinion brief" in render_brief(rows, "test")
