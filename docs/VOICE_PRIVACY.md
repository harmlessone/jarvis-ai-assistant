# Voice Interaction and Privacy

Jarvis offers optional browser-based speech recognition and speech synthesis. Text chat remains available when voice is disabled or unsupported.

## Consent flow

- The microphone control starts disabled.
- The user must check the microphone-consent box before voice input can start.
- Starting voice input may trigger the browser's own microphone-permission prompt.
- Recognized text is placed in the message field for review and is not sent automatically.
- Unchecking consent stops active recognition and disables voice input.

## Audio handling

The Jarvis application does not upload raw microphone audio to its FastAPI backend and does not write microphone recordings to PostgreSQL or Git.

Browser speech recognition may process audio locally or through services operated by the browser vendor. That behavior depends on the browser, operating system and vendor settings. Users should review their browser's privacy terms before enabling voice input.

## Spoken replies

Spoken replies are optional and off by default. When enabled, the browser's speech-synthesis implementation reads the text response. The application does not create a reusable voice clone or training dataset from this feature.

## Limitations

- Browser speech-recognition support varies.
- Microphone permission may be denied by browser or operating-system settings.
- Recognition accuracy varies by language, accent, background noise and vendor service.
- The consent checkbox controls this application interface; it does not replace the browser's permission controls.
- A production deployment should add a clear privacy notice, jurisdiction-specific review and tested deletion procedures before processing real customer conversations.

## Dataset status

This feature does not add an audio dataset. Any future test recordings must follow [the audio data-governance policy](DATA_GOVERNANCE.md) and include a completed provenance manifest.
