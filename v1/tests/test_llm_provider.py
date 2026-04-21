import asyncio
import os
import sys
import types

from v1.simulation.run import _build_llm
from v1.simulation.llm import RuleBasedLLM


class _FakeCompletions:
    def __init__(self):
        self.called = 0

    def create(self, **kwargs):
        self.called += 1

        class _Resp:
            class _Choice:
                class _Msg:
                    content = "ok-from-fake-openai"

                message = _Msg()

            choices = [_Choice()]

        return _Resp()


class _FakeOpenAIClient:
    def __init__(self, **kwargs):
        self.chat = types.SimpleNamespace(completions=_FakeCompletions())


def test_openai_provider_path_calls_client(monkeypatch):
    fake_module = types.SimpleNamespace(OpenAI=_FakeOpenAIClient)
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    llm = _build_llm(
        {
            "llm_request": {
                "request_type": "openai",
                "allow_openai_under_pytest": True,
                "api_key": "k",
                "base_url": "https://example.com/v1",
                "model": "demo",
            }
        }
    )

    out = asyncio.run(llm.acompletion("hello"))

    assert llm.provider == "openai"
    assert llm.call_count == 1
    assert out == "ok-from-fake-openai"


def test_openai_is_disabled_under_pytest_by_default(monkeypatch):
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "1")
    llm = _build_llm(
        {
            "llm_request": {
                "request_type": "openai",
                "api_key": "k",
                "base_url": "https://example.com/v1",
                "model": "demo",
            }
        }
    )
    assert isinstance(llm, RuleBasedLLM)
