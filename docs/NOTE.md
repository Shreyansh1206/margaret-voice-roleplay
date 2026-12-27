# Practise with Margaret: design note

**What it is.** A local web prototype. A student speaks with Margaret, who answers aloud, remembers the conversation and reacts to how she is treated. It ends with short feedback on communication, consent and dignity.

## Design choices

- **Getting the shower done is not the goal.** Margaret may never say yes. Accepting her "no" and offering to come back raises her trust more than any other single behaviour.
- **The AI judges and the code decides.** One model listens and picks behaviours from a fixed list. Simple rules in code turn them into a trust score, which sets Margaret's mood. Trust is slower to win than to lose. A trainer can read and change these rules.
- **It listens to the audio, not just the words,** so a sharp or hurried tone can count even when the words are polite.
- **Distress is checked before Margaret replies.** If it is clear, the role-play ends with a fixed message in a different voice that points to a trainer. If it is uncertain, the app pauses and asks. There is a backup list of key phrases, and an "I need to stop" button that is always there.
- **Feedback has no score,** and any quote the student did not actually say is removed.
- **Push to talk, not live conversation.** It is slower, but allows the safety check before every reply.

## Limitations

- The trust points and distress rules are my own judgement. No aged care trainer or clinician has checked them.
- The AI can mishear, misread tone (perhaps more often with some accents) or miss distress. It does not replace a trainer nearby.
- Margaret is one scripted personality, not a picture of everyone with memory loss.
- **It runs on Gemini's free tier, so limits can affect the experience.** In a six-turn test, replies took 4 to 22 seconds before the voice was added, and some calls failed and had to be repeated. When the voice limit is reached, a backup voice takes over.
- The student cannot interrupt naturally. The app is in English only and has no login.
- It has been tested only with a few scripted conversations, using an AI voice and my own recorded voice, not with students.

## Cost per session

Measured in the four-turn session shown in the demo video, at Gemini's paid prices from 1 January 2027:

| Part | Tokens (in / out) | US$ |
|---|---|---|
| Listening, replies and feedback (3.5 Flash-Lite) | 5,240 / 2,154 | 0.007 |
| Margaret's voice (3.8 Flash TTS), 5 lines | 177 / 1,428 | 0.026 |
| **Total** | | **about 0.03** |

Longer sessions cost more, at very roughly one cent a turn. Most of the cost is the voice. The free tier allowed only 10 requests a day to the main voice model when tested, so it suits a demo and not a class. Real students should use the paid tier, where Google says it does not use the content to improve its products.

## Next steps

1. Have aged care trainers, and people living with memory loss, review Margaret, the rules and the feedback.
2. Test the distress check on a set of acted recordings with different accents, counting misses and false alarms.
3. Try it with a small group of students, with a trainer present and their consent.
4. Shorten the wait, then add logins, a trainer alert and more scenarios.
