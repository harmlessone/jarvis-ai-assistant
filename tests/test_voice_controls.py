from pathlib import Path


INDEX_HTML = Path(__file__).parents[1] / "index.html"


def test_voice_input_requires_explicit_consent():
    html = INDEX_HTML.read_text(encoding="utf-8")

    assert 'id="microphoneConsent" type="checkbox"' in html
    assert 'id="voiceButton" type="button" disabled' in html
    assert "!microphoneConsent.checked" in html


def test_transcript_is_reviewed_before_sending():
    html = INDEX_HTML.read_text(encoding="utf-8")

    assert "input.value = transcript" in html
    assert "Review or edit it, then press Send" in html


def test_chat_messages_are_not_inserted_as_html():
    html = INDEX_HTML.read_text(encoding="utf-8")

    assert "innerHTML" not in html
    assert "message.textContent = text" in html


def test_voice_feature_has_text_fallback_and_no_storage_claim():
    html = INDEX_HTML.read_text(encoding="utf-8")

    assert "Text chat remains available" in html
    assert "This app does not store microphone audio" in html
