from pathlib import Path

INDEX_HTML = Path(__file__).parents[1] / "index.html"
APP_JS = Path(__file__).parents[1] / "static" / "app.js"


def test_voice_input_requires_explicit_consent():
    html = INDEX_HTML.read_text(encoding="utf-8")
    javascript = APP_JS.read_text(encoding="utf-8")

    assert 'id="microphoneConsent" type="checkbox"' in html
    assert 'id="voiceButton" type="button" disabled' in html
    assert "!microphoneConsent.checked" in javascript


def test_transcript_is_reviewed_before_sending():
    javascript = APP_JS.read_text(encoding="utf-8")

    assert "input.value = transcript" in javascript
    assert "Review or edit it, then press Send" in javascript


def test_chat_messages_are_not_inserted_as_html():
    html = INDEX_HTML.read_text(encoding="utf-8")
    javascript = APP_JS.read_text(encoding="utf-8")

    assert "innerHTML" not in html
    assert "innerHTML" not in javascript
    assert "message.textContent = text" in javascript


def test_voice_feature_has_text_fallback_and_no_storage_claim():
    html = INDEX_HTML.read_text(encoding="utf-8")
    javascript = APP_JS.read_text(encoding="utf-8")

    assert "Text chat remains available" in javascript
    assert "This app does not store microphone audio" in html


def test_browser_assets_support_strict_content_security_policy():
    html = INDEX_HTML.read_text(encoding="utf-8")

    assert "<style>" not in html
    assert "<script>" not in html
    assert 'href="/static/styles.css"' in html
    assert 'src="/static/app.js"' in html
