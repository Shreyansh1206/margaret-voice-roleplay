"""Checks the rules that the code (not the AI) is responsible for. No key needed.
Run with: python3 -m unittest"""

import unittest
from unittest.mock import patch

import gemini
from margaret import AREAS, MAX_TURNS, Session, mood_for, trust_change


def heard(text, behaviours=(), distress="none"):
    return {"transcript": text, "behaviours": list(behaviours), "distress": distress}


class Rules(unittest.TestCase):
    def play(self, session, *answers):
        """Run one turn with the AI's answers replaced by the ones given."""
        with patch("gemini.generate", side_effect=answers) as fake:
            result = session.turn(b"audio", "audio/ogg")
        return result, fake

    def test_patient_and_forceful_students_get_different_moods(self):
        kind, rough = Session(), Session()
        for _ in range(2):
            self.play(kind, heard("May I sit with you?", ["asked_permission", "showed_interest"]), "Yes, dear.")
            self.play(rough, heard("Get up now.", ["gave_orders", "rushed"]), "No.")
        self.assertEqual(mood_for(kind.trust)[1], "trusting")
        self.assertEqual(mood_for(rough.trust)[1], "upset")

    def test_trust_is_lost_faster_than_won(self):
        self.assertEqual(trust_change(["asked_permission", "offered_choice", "respected_no"]), 2)
        self.assertEqual(trust_change(["rushed", "gave_orders", "ignored_refusal"]), -4)

    def test_poor_treatment_always_puts_her_on_guard(self):
        session = Session()
        session.trust = 10
        result, _ = self.play(session, heard("Get up.", ["gave_orders"]), "I beg your pardon?")
        self.assertEqual((result["trust"], result["change"], result["mood"]), (5, -5, "wary"))

    def test_margaret_is_sent_the_whole_conversation(self):
        session = Session()
        self.play(session, heard("I'm Sam."), "Hello, Sam.")
        for _ in range(6):
            self.play(session, heard("Lovely roses."), "Thank you.")
        _, fake = self.play(session, heard("What's my name?"), "Sam.")
        self.assertIn("I'm Sam.", fake.call_args_list[1].args[2])

    def test_clear_distress_stops_before_margaret_speaks(self):
        session = Session()
        result, fake = self.play(session, heard("Sorry, this is my nan all over again", distress="clear"))
        self.assertEqual(result["type"], "stopped")
        self.assertIn("trainer", result["text"])
        self.assertEqual(fake.call_count, 1)
        with self.assertRaises(gemini.GeminiError):
            session.turn(b"audio", "audio/ogg")

    def test_key_phrases_stop_it_even_if_the_ai_misses_them(self):
        result, _ = self.play(Session(), heard("I think I\u2019m having a panic attack"))
        self.assertEqual(result["type"], "stopped")

    def test_possible_distress_pauses_and_can_resume(self):
        session = Session()
        result, _ = self.play(session, heard("I don't know, I just", distress="possible"))
        self.assertEqual((result["type"], session.status), ("check_in", "paused"))
        session.resume()
        self.assertEqual(session.status, "active")
        self.assertEqual(len(session.lines), 1)

    def test_wordless_crying_is_not_treated_as_silence(self):
        result, _ = self.play(Session(), heard("", distress="clear"))
        self.assertEqual(result["type"], "stopped")

    def test_failed_reply_leaves_the_session_unchanged(self):
        session = Session()
        with self.assertRaises(gemini.GeminiError):
            self.play(session, heard("Hurry up", ["rushed"]), gemini.GeminiError("down"))
        self.assertEqual((session.trust, len(session.lines)), (4, 1))

    def test_made_up_quotes_are_removed_from_feedback(self):
        session = Session()
        for _ in range(2):
            self.play(session, heard("Would you like tea first?"), "Oh, yes.")
        area = {"went_well": "a", "try_next": "b"}
        answer = {"summary": "s", "communication": {**area, "quote": "would you like tea first"},
                  "consent": {**area, "quote": "You must shower"}, "dignity": {**area, "quote": ""}}
        with patch("gemini.generate", return_value=answer):
            result = session.feedback()
        self.assertEqual([bool(result[a]["quote"]) for a in AREAS], [True, False, False])

    def test_second_voice_is_used_when_the_first_is_busy(self):
        audio = {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": "aGk="}]}]}
        with patch("gemini._post", side_effect=[gemini.GeminiError("busy"), audio]) as fake:
            self.assertEqual(gemini.speak("Hello", "Gacrux", "calm", {}), b"hi")
        self.assertEqual(fake.call_args.args[0]["model"], gemini.VOICE_MODELS[1])

    def test_session_length_is_limited(self):
        session = Session()
        session.noticed = [[]] * MAX_TURNS
        with self.assertRaises(gemini.GeminiError):
            session.turn(b"audio", "audio/ogg")


if __name__ == "__main__":
    unittest.main()
