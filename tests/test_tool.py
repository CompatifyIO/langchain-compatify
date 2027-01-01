import pytest
import requests

from langchain_compatify import CompatifyCheck


class Reply:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


GOOD = {"confidence": 0.92, "source_name": "HP", "freshness_status": "fresh"}


@pytest.mark.parametrize(
    ("status", "body", "answer"),
    [
        (200, {**GOOD, "compatible": True}, "yes"),
        (200, {**GOOD, "compatible": False}, "no"),
        (200, {**GOOD, "compatible": None}, "unknown"),
        (200, {**GOOD, "compatible": True, "confidence": 0.6}, "unknown"),
        (200, {**GOOD, "compatible": True, "confidence": None}, "unknown"),
        (200, {**GOOD, "compatible": True, "under_review": True}, "unknown"),
        (404, {}, "unknown"),
    ],
)
def test_answers(monkeypatch, status, body, answer):
    sent = {}

    def post(url, **kwargs):
        sent.update(kwargs, url=url)
        return Reply(status, body)

    monkeypatch.setattr(requests, "post", post)
    tool = CompatifyCheck(api_key="test")
    result = tool.invoke({"accessory": "HP 67XL ink", "device": "HP DeskJet 2755e"})
    assert result["answer"] == answer
    assert sent["json"] == {"query": "Does HP 67XL ink work with HP DeskJet 2755e?"}
    assert sent["headers"]["Authorization"] == "Bearer test"


@pytest.mark.parametrize(
    ("notes", "note"),
    [
        ("Compatify record: For PS4 games only.", "For PS4 games only."),
        ("Charges at 20W.", "Charges at 20W."),
        ("Compatify record: 'nespresso_vertuo' is accepted.", None),
        (None, None),
    ],
)
def test_note(monkeypatch, notes, note):
    body = {**GOOD, "compatible": True, "notes": notes}
    monkeypatch.setattr(requests, "post", lambda *a, **k: Reply(200, body))
    result = CompatifyCheck(api_key="test").invoke({"accessory": "a", "device": "b"})
    assert result["note"] == note


@pytest.mark.parametrize("status", [401, 402, 429, 500])
def test_errors_are_raised(monkeypatch, status):
    monkeypatch.setattr(requests, "post", lambda *a, **k: Reply(status, {}))
    with pytest.raises(requests.HTTPError):
        CompatifyCheck(api_key="test").invoke({"accessory": "a", "device": "b"})


def test_key_is_needed_and_hidden(monkeypatch):
    monkeypatch.delenv("COMPATIFY_API_KEY", raising=False)
    with pytest.raises(ValueError, match="COMPATIFY_API_KEY"):
        CompatifyCheck()
    monkeypatch.setenv("COMPATIFY_API_KEY", "secret-value")
    assert "secret-value" not in repr(CompatifyCheck())
