import json

import pytest

from src import ai_assistant as ai


def row(course, semester, section="A8", day="Monday"):
    return dict(course=course, section=section, faculty="Teacher 1", room="R101",
                day=day, start="09:00", end="10:15", _semester=semester)


def mock_model(monkeypatch, ids):
    calls = []

    def request(path, body=None, timeout=5):
        calls.append((path, body))
        if path == "/api/tags":
            return {"models": [{"name": ai.DEFAULT_MODEL, "size": 100}]}
        return {"done": True, "message": {"content": json.dumps({"ids": ids})}}

    monkeypatch.setattr(ai, "_request", request)
    return calls


def test_scope_source_rows_and_preserve_details(monkeypatch):
    rows = [row("Old course", "3"), row("AI", "5"), row("CV", "5", day="Tuesday"), row("ML", "5", "A9")]
    calls = mock_model(monkeypatch, [2])
    result = ai.select_with_ai(rows, "5th semester A8 ki Tuesday classes")
    assert result.candidate_count == 2
    assert result.rows == [rows[2]]
    body = calls[-1][1]
    data = json.loads(body["messages"][1]["content"])
    assert [r["course"] for r in data["source_sessions"]] == ["AI", "CV"]
    assert body["stream"] is False


def test_unclear_semester_does_not_call_ai(monkeypatch):
    calls = mock_model(monkeypatch, [1])
    with pytest.raises(ai.AIError, match="Choose a semester"):
        ai.select_with_ai([row("One", "3"), row("Two", "5")], "Section A8")
    assert calls == []


def test_explicit_scope_conflict():
    with pytest.raises(ai.AIError, match="disagree"):
        ai.scoped_candidates([row("AI", "5")], "Section A8 from 5th semester", semester="3")


@pytest.mark.parametrize("ids", [[9], [1, 1], [True], ["1"]])
def test_invalid_ids_never_import(monkeypatch, ids):
    mock_model(monkeypatch, ids)
    with pytest.raises(ai.AIError, match="Nothing was imported"):
        ai.select_with_ai([row("AI", "5")], "Section A8")


def test_no_rows_and_large_scope_do_not_call_model(monkeypatch):
    calls = mock_model(monkeypatch, [1])
    assert ai.select_with_ai([row("AI", "5")], "Section A9").rows == []
    with pytest.raises(ai.AIError, match="narrower"):
        ai.select_with_ai([row(str(i), "5") for i in range(41)], "Section A8")
    assert calls == []


def test_installed_models_ignores_cloud(monkeypatch):
    monkeypatch.setattr(ai, "_request", lambda *_: {"models": [
        {"name": "qwen2.5:3b", "size": 100},
        {"name": "other:cloud", "size": 100},
        {"name": "alias:latest", "size": 100, "remote_host": "https://ollama.com"},
        {"name": "incomplete:latest", "size": 0},
    ]})
    assert ai.installed_models() == ["qwen2.5:3b"]
