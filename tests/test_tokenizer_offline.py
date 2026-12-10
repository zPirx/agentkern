"""AGENTKERN_OFFLINE keeps the tokenizer from fetching its vocabulary; unset, the last-resort fetch is tried as before."""
from pathlib import Path

import pytest

from agentkern import tokenizer as tok

SEED = Path("/tmp/qwen36_tokenizer.json")


@pytest.fixture
def fetches(tmp_path, monkeypatch):
    if SEED.exists():
        pytest.skip("a seeded vocabulary in /tmp resolves before the fetch")
    monkeypatch.setenv("AGENTKERN_CONFIG", str(tmp_path))
    calls = []
    monkeypatch.setattr(tok.TokenCounter, "_try_fetch", lambda self, repo, name, dest: calls.append(repo))
    return calls


def test_offline_never_fetches(fetches, monkeypatch):
    monkeypatch.setenv("AGENTKERN_OFFLINE", "1")
    counter = tok.TokenCounter("qwen3")
    assert not counter.is_exact
    assert fetches == []


def test_online_tries_the_fetch(fetches, monkeypatch):
    monkeypatch.delenv("AGENTKERN_OFFLINE", raising=False)
    tok.TokenCounter("qwen3").is_exact
    assert fetches == ["Qwen/Qwen3.6-27B"]
