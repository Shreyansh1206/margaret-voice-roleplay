# Practise with Margaret

A small voice role-play for aged care students. The student talks with Margaret, a fictional 82-year-old resident with mild memory loss who doesn't want a shower. They then get short feedback on communication, consent and dignity.

## Run it

You need Python 3.10 or later, a microphone, and a Gemini API key from [Google AI Studio](https://aistudio.google.com/). There is nothing to install.

1. Copy `.env.example` to `.env` and put your key after `GEMINI_API_KEY=`.
2. Run `python3 server.py`.
3. Open <http://localhost:8000>, press **Meet Margaret**, and allow the microphone.

Press **Speak**, talk, then press **Done, send it**. Tick **Trainer view** to see what the app noticed and how Margaret's trust changed.

## Free tier limits

This prototype was built and tested on Gemini's free tier, which can affect the experience:

- **Voice:** on 25 December 2026, the main voice model allowed 3 requests a minute and 10 a day, and each line Margaret speaks is one request. After that she uses a backup AI voice, then the browser's own voice, which sounds more robotic.
- **Speed:** replies took 4 to 22 seconds in testing, and some calls timed out or were refused because the model was busy. The app retries by itself. If it still shows an error, press **Speak** and say the line again. Nothing earlier in the conversation is lost.

A key with billing turned on has higher limits, though busy periods may still happen.

## Tests

Run the tests with `python3 -m unittest`. They don't need a key.

## How a turn works

1. The browser records the student and sends the audio to the Python server. The key stays on the server.
2. A Gemini model writes down what was said, picks behaviours from a fixed list (such as "offered a choice" or "pushed past her no"), and rates distress.
3. If the student seems distressed, the code stops or pauses the role-play before Margaret is asked for a reply.
4. Otherwise the code adds up the points for those behaviours to give Margaret's trust, from 0 to 10. Trust sets her mood.
5. A second call to the model writes Margaret's reply from the whole conversation and that mood, and a speech model says it aloud. If that is busy, a second speech model is tried, then the browser's own voice.

| File | What it does |
|---|---|
| `margaret.py` | Margaret's character, the trust points, the distress rules and the feedback |
| `gemini.py` | Calls to Gemini, and the cost calculation |
| `server.py` | The local web server |
| `static/` | The page: recording, playback and display |
| `test_margaret.py` | Tests for the rules that are in code |

## Privacy

Margaret and her story are invented, and no real student or resident data is used. Conversations are held in memory only: they are removed when feedback is given or the role-play is stopped, and abandoned ones are cleared after an hour, when the next session starts. Audio goes to Google. On Gemini's free tier, Google may use it to improve its products and people may review it, so don't say anything personal.

The app runs on your own computer only. It has no login, so it isn't ready to put on the internet.
