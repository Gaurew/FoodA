import json
import unittest
from unittest.mock import patch

from fooda.catalog import load_fixture
from fooda.diner_voice import DinerTurn, Exchange, answer, greeting, with_audio
from fooda.sarvam_voice import complete


def model_response(text, dishes=(), language="en-IN"):
    reply = {"text": text, "language": language, "dishes": list(dishes)}
    return json.dumps(reply)


class DinerVoiceTests(unittest.TestCase):
    def setUp(self):
        self.izipizi = load_fixture("izipizi")
        self.juniper = load_fixture("demo")

    def test_greeting_names_active_restaurant(self):
        self.assertIn("Izipizi Street", greeting(self.izipizi.restaurant.name))
        self.assertIn("Juniper Café", greeting(self.juniper.restaurant.name))

    def test_questions_and_unconfirmed_reactions_do_not_add(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("Please check the menu.")):
            for text in ("Add two Sukuna?", "Sukuna sounds good", "Yes", "I want something light"):
                with self.subTest(text=text):
                    reply = answer(self.izipizi, DinerTurn(text=text))
                    self.assertIsNone(reply.draft)
                    self.assertFalse(reply.edits)

    def test_explicit_hinglish_selection_and_english_correction(self):
        first = answer(self.izipizi, DinerTurn(text="दो Sukuna add कर दो"))
        self.assertEqual(len(first.draft), 1)
        self.assertEqual(first.draft[0].quantity, 2)
        turn = DinerTurn(text="Actually, make that three.", draft=first.draft)
        correction = answer(self.izipizi, turn)
        self.assertEqual([(line.item_id, line.quantity) for line in correction.draft], [(first.draft[0].item_id, 3)])
        self.assertFalse(first.edits or correction.edits)

    def test_supported_mild_portion_is_part_of_total(self):
        reply = answer(self.juniper, DinerTurn(text="Two chicken ramen, one mild."))
        self.assertEqual([(line.item_id, line.quantity, line.mild) for line in reply.draft], [("ramen_chicken", 2, 1)])
        with patch("fooda.diner_voice.complete", return_value=model_response("Please clarify.")):
            unsupported = answer(self.izipizi, DinerTurn(text="Two Sukuna, one mild."))
        self.assertIsNone(unsupported.draft)
        self.assertFalse(unsupported.edits)

    def test_cart_edit_is_atomic_when_one_dish_is_unresolved(self):
        reply = answer(self.izipizi, DinerTurn(text="Add Sukuna and imaginary soup"))
        self.assertIsNone(reply.draft)
        self.assertFalse(reply.edits)

    def test_strict_dietary_turn_has_no_cart_edits_or_provider_call(self):
        with patch("fooda.diner_voice.complete") as sarvam:
            reply = answer(self.izipizi, DinerTurn(text="I have a peanut allergy. Add two Sukuna."))
        sarvam.assert_not_called()
        self.assertTrue(reply.staff_check)
        self.assertFalse(reply.edits)
        self.assertIsNone(reply.draft)

    def test_model_reply_cannot_add_items_and_prior_preferences_still_apply(self):
        model_reply = model_response("Please check the menu.")
        with patch("fooda.diner_voice.complete", return_value=model_reply):
            reply = answer(self.juniper, DinerTurn(
                text="Add two chicken ramen.",
                history=[Exchange(prompt="I am vegetarian", text="Here are some vegetarian options.")],
            ))
        self.assertFalse(reply.edits)


    def test_short_pauses_and_reactions_do_not_synthesize_audio(self):
        with patch("fooda.diner_voice.complete") as sarvam:
            for phrase in ("One moment", "हम्म", "Sounds good"):
                result = with_audio(answer(self.izipizi, DinerTurn(text=phrase)))
                self.assertEqual(result.silence_reason, "pause_or_reaction")
                self.assertIsNone(result.audio)
                self.assertFalse(result.edits)
        sarvam.assert_not_called()

    def test_menu_questions_and_cravings_use_the_same_reply_path(self):
        for phrase in ("Tell me about Sukuna", "I feel like something crunchy and vegetarian"):
            with self.subTest(phrase=phrase):
                model = model_response("Sukuna has crunchy avocado tempura.", ["Sukuna"])
                with patch("fooda.diner_voice.complete", return_value=model) as sarvam:
                    result = answer(self.izipizi, DinerTurn(text=phrase))
                schema = sarvam.call_args.args[1]
                self.assertEqual(set(schema["properties"]), {"text", "language", "dishes"})
                self.assertIn("avocado tempura", result.text)
                self.assertFalse(result.edits)

    def test_reply_uses_detected_diner_language(self):
        model = model_response("Sukuna में avocado tempura है।", ["Sukuna"], language="hinglish")
        with patch("fooda.diner_voice.complete", return_value=model):
            reply = answer(self.izipizi, DinerTurn(text="Sukuna में क्या है?", language="en-IN"))
        self.assertEqual(reply.language, "hinglish")

    def test_marwari_question_has_price_evidence_and_generic_reply_requests_clarification(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("Ye try kro.", language="hi-IN")) as model:
            reply = answer(self.izipizi, DinerTurn(text="Sukuna कितरा रो है?", reported_language="hi-IN"))
        instructions = model.call_args.args[0][0]["content"]
        self.assertIn("Rajasthani (Marwari)", instructions)
        self.assertIn('"price_rupees":"745.00"', instructions)
        self.assertEqual(reply.language, "rajasthani")
        self.assertIn("फेर", reply.text)
        self.assertFalse(reply.dish_ids or reply.edits)

    def test_followup_keeps_opening_language(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("Sukuna रो दाम 745 रुपया है.", language="rajasthani")) as model:
            reply = answer(self.izipizi, DinerTurn(
                text="How much?", reported_language="en-IN", language="rajasthani",
                history=[Exchange(prompt="Sukuna में कांई है?", text="Sukuna में avocado tempura है।")],
            ))
        self.assertIn("Reply in Rajasthani (Marwari)", model.call_args.args[0][0]["content"])
        self.assertEqual(reply.language, "rajasthani")

    def test_hosted_completion_has_a_reasoning_budget(self):
        with patch.dict("os.environ", clear=True), patch("fooda.sarvam_voice._post") as post:
            post.return_value = {"choices": [{"message": {"content": "{}"}}]}
            complete([], {})
        payload = post.call_args.kwargs["payload"]
        self.assertEqual(payload["model"], "sarvam-105b")
        self.assertEqual(payload["reasoning_effort"], "medium")
        self.assertGreaterEqual(payload["max_tokens"], 2048)

    def test_marwari_draft_readback_keeps_language_during_short_corrections(self):
        turn = DinerTurn(
            text="Two Sukuna", language="rajasthani",
            history=[Exchange(prompt="Sukuna में कांई है?", text="Sukuna में avocado tempura है।")],
        )
        with patch("fooda.diner_voice.complete") as model:
            reply = answer(self.izipizi, turn)
        model.assert_not_called()
        self.assertEqual(reply.language, "rajasthani")
        self.assertEqual(reply.draft[0].quantity, 2)
        self.assertIn("सा", reply.text)
        self.assertFalse(reply.edits)

    def test_detected_gujarati_carries_through_to_draft_readback(self):
        with patch("fooda.diner_voice.complete", side_effect=[
            model_response("Sukuna માં avocado tempura છે.", ["Sukuna"], "gu-IN"),
            json.dumps({"text": "બરાબર, {choices}."}),
        ]) as model:
            first = answer(self.izipizi, DinerTurn(text="Sukuna માં શું છે?"))
            reply = answer(self.izipizi, DinerTurn(
                text="Two Sukuna", language=first.language,
                history=[Exchange(prompt="Sukuna માં શું છે?", text=first.text)],
            ))
        self.assertEqual(reply.language, "gu-IN")
        self.assertEqual(reply.text, "બરાબર, 2 Sukuna.")
        self.assertIn("Gujarati", model.call_args.args[0][0]["content"])
        self.assertEqual(reply.draft[0].quantity, 2)
        self.assertFalse(reply.edits)

    def test_greeting_alone_does_not_pick_a_language(self):
        with patch("fooda.diner_voice.complete") as model:
            self.assertFalse(answer(self.izipizi, DinerTurn(text="राम राम सा।")).text)
        model.assert_not_called()

    def test_choices_and_corrections_reach_cart_only_on_explicit_finalization(self):
        staged = answer(self.juniper, DinerTurn(text="Two chicken ramen, one mild."))
        self.assertFalse(staged.edits)
        self.assertEqual(staged.draft[0].quantity, 2)
        self.assertEqual(staged.draft[0].mild, 1)

        corrected = answer(self.juniper, DinerTurn(
            text="Actually, make that three.", draft=staged.draft,
        ))
        self.assertFalse(corrected.edits)
        self.assertEqual(corrected.draft[0].quantity, 3)

        yes = answer(self.juniper, DinerTurn(text="Sounds good.", draft=corrected.draft))
        self.assertFalse(yes.edits)
        self.assertIsNone(yes.draft)

        final = answer(self.juniper, DinerTurn(
            text="Add these to my cart.", draft=corrected.draft,
        ))
        self.assertEqual(final.draft, [])
        self.assertEqual([(edit.item_id, edit.quantity, edit.mild) for edit in final.edits], [("ramen_chicken", 3, 1)])

    def test_typed_choice_can_be_removed_before_finalization(self):
        staged = answer(self.izipizi, DinerTurn(text="Two Sukuna"))
        self.assertFalse(staged.edits)
        self.assertEqual(staged.draft[0].quantity, 2)
        skipped = answer(self.izipizi, DinerTurn(text="Actually skip Sukuna.", draft=staged.draft))
        self.assertFalse(skipped.edits)
        self.assertEqual(skipped.draft, [])

    def test_recommendation_stops_after_the_menu_advice(self):
        model = model_response("Sukuna has crunchy avocado tempura. Want to share one roll?", dishes=["Sukuna"])
        with patch("fooda.diner_voice.complete", return_value=model):
            reply = answer(self.izipizi, DinerTurn(
                text="What would you recommend for vegetarian sushi?",
            ))
        self.assertEqual(reply.text, "Sukuna has crunchy avocado tempura.")
        self.assertFalse(reply.edits)

    def test_two_explicit_dishes_stay_in_draft_and_finalize_together(self):
        for text, quantities in (
            ("Add Sukuna and add Naruto", [1, 1]),
            ("Add a Sukuna, and two Naruto", [1, 2]),
            ("Sukuna add kar do aur Naruto add kar do", [1, 1]),
        ):
            with self.subTest(text=text):
                staged = answer(self.izipizi, DinerTurn(text=text))
                self.assertFalse(staged.edits)
                final = answer(self.izipizi, DinerTurn(text="Add these to my cart", draft=staged.draft))
                self.assertEqual([edit.quantity for edit in final.edits], quantities)
                self.assertEqual([edit.item_id for edit in final.edits],
                                 ["veg_sushi_rolls_sukuna", "non_veg_sushi_rolls_naruto"])
                self.assertEqual(final.draft, [])

    def test_add_this_and_that_uses_exactly_two_recent_dishes(self):
        for recent in ("Sukuna or Naruto could work.", "Sukuna is a crunchy option."):
            with self.subTest(recent=recent):
                result = answer(self.izipizi, DinerTurn(
                    text="Add this and that", history=[Exchange(prompt="What do you suggest?", text=recent)],
                ))
                self.assertFalse(result.edits)
                self.assertEqual(len(result.draft or []), 2 if "Naruto" in recent else 0)
                if "Naruto" not in recent:
                    self.assertIn("names", result.text)

    def test_multi_dish_choice_preserves_supported_variant(self):
        result = answer(self.juniper, DinerTurn(text="Add two chicken ramen, one mild, and add lotus root"))
        self.assertFalse(result.edits)
        self.assertEqual([(line.quantity, line.mild) for line in result.draft], [(2, 1), (1, 0)])

    def test_spoken_hinglish_uses_respectful_diner_address(self):
        model = model_response("Tum ye try kr skte ho. आप इसे try करो।", ["Sukuna"], language="hinglish")
        with patch("fooda.diner_voice.complete", return_value=model) as sarvam:
            result = answer(self.izipizi, DinerTurn(text="Sukuna में क्या है?"))
        self.assertEqual(result.text, "aap ye try kar sakte hain. आप इसे try कीजिए।")
        self.assertIn("aap", sarvam.call_args.args[0][0]["content"])

    def test_mixed_spoken_selection_resolves_both_dishes_and_prompts_for_requests(self):
        catalog = self.izipizi
        turn = DinerTurn(
            text="अच्छा ठीक है, एक काम करते हैं, coffee with pearl add करते हैं and आप starting में "
                 "you were telling me about the garlic chicken, right? वो एक add करते हैं।",
            history=[Exchange(prompt="Chicken?", text="You could try Spicy Hot Garlic Chicken.")],
        )
        with patch("fooda.diner_voice.complete") as sarvam:
            selected = answer(catalog, turn)
        sarvam.assert_not_called()
        self.assertEqual([line.quantity for line in selected.draft], [1, 1])
        self.assertEqual(selected.dish_ids, ["cocktails_coffee_with_pearls", "dim_sum_and_bao_spicy_hot_garlic_chicken"])
        self.assertFalse(selected.edits)
        final = answer(catalog, DinerTurn(text="Add these to my cart", draft=selected.draft))
        self.assertEqual([line.item_id for line in final.edits], selected.dish_ids)
        self.assertIn("additional requests", final.text)

    def test_chicken_reference_uses_recent_named_dish_without_guessing(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("Which chicken dish?")):
            unclear = answer(self.izipizi, DinerTurn(text="Add the chicken thing again"))
        self.assertIsNone(unclear.draft)
        result = answer(self.izipizi, DinerTurn(
            text="Add the chicken thing again",
            history=[Exchange(prompt="Chicken?", text="Try Spicy Hot Garlic Chicken.")],
        ))
        self.assertEqual(result.draft[0].item_id, "dim_sum_and_bao_spicy_hot_garlic_chicken")
        self.assertFalse(result.edits)

    def test_finalization_rechecks_constraints_without_discarding_draft(self):
        staged = answer(self.juniper, DinerTurn(text="Two chicken ramen"))
        blocked = answer(self.juniper, DinerTurn(
            text="Add these to my cart.", draft=staged.draft, ordering_blocked=True,
        ))
        self.assertFalse(blocked.edits)
        self.assertIsNone(blocked.draft)



if __name__ == "__main__":
    unittest.main()
