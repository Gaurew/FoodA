import json
import unittest
from unittest.mock import patch

from fooda.catalog import MenuModifier, load_fixture
from fooda.diner_voice import DinerTurn, Exchange, answer, greeting, with_audio
from fooda.sarvam_voice import complete
from fooda.voice_menu import DRINK_CATEGORIES


def model_response(text, language="en-IN"):
    reply = {"text": text, "language": language}
    return json.dumps(reply)


class DinerVoiceTests(unittest.TestCase):
    def setUp(self):
        self.izipizi = load_fixture()

    def test_spoken_menu_add_uses_cart_tool_and_returns_updated_items(self):
        items = [
            "black_bear_boba_seabuckthorn_iced_tea_green_apple_boba",
            "dim_sum_and_bao_truffle_chicken_xiao_long_bao",
        ]
        with (
            patch("fooda.diner_voice.propose_cart_edit", return_value=json.dumps({"item_ids": items})) as tool,
            patch("fooda.diner_voice.complete", return_value=model_response(
                "Cart वाला काम अलग से होता है, मैं वहाँ कुछ नहीं कर सकती।", "hinglish",
            )) as model,
        ):
            reply = answer(self.izipizi, DinerTurn(
                text="Can you add a sea buckthorn drink and xiaolongbao to the menu?",
            ))
        self.assertEqual([(edit.item_id, edit.quantity) for edit in reply.edits], [(item_id, 1) for item_id in items])
        self.assertEqual(len(reply.draft), 2)
        tool.assert_called_once()
        model.assert_not_called()

        with patch("fooda.diner_voice.propose_cart_edit", return_value=json.dumps({"item_ids": [*items, items[0]]})):
            reply = answer(self.izipizi, DinerTurn(text="Ye two sea buckthorn drinks aur xiaolongbao menu mein add kar do."))
        self.assertEqual([(edit.item_id, edit.quantity) for edit in reply.edits], [(items[0], 2), (items[1], 1)])
        self.assertEqual(len(reply.draft), 2)

    def test_cart_tool_cannot_substitute_a_dish_or_add_part_of_an_unresolved_pair(self):
        with patch("fooda.diner_voice.propose_cart_edit", return_value='{"item_ids":["veg_sushi_rolls_sukuna"]}') as tool:
            result = answer(self.izipizi, DinerTurn(text="Add two sea buckthorn drinks and xiaolongbao to the cart."))
        tool.assert_called_once()
        self.assertFalse(result.edits)
        self.assertIsNone(result.draft)
        with patch("fooda.diner_voice.propose_cart_edit") as tool:
            result = answer(self.izipizi, DinerTurn(text="Add sea buckthorn and an unknown dish to the menu."))
        tool.assert_not_called()
        self.assertFalse(result.edits)
        self.assertIsNone(result.draft)

    def test_add_both_uses_two_dishes_discussed_in_successive_turns(self):
        history = [
            Exchange(prompt="What is the seabuckthorn drink?", text="Seabuckthorn Iced Tea comes with Green Apple Boba.",
                     dish_ids=["black_bear_boba_seabuckthorn_iced_tea_green_apple_boba"]),
            Exchange(prompt="What is xiaolongbao?", text="Truffle Chicken Xiao Long Bao comes with a ginger-vinegar dip.",
                     dish_ids=["dim_sum_and_bao_truffle_chicken_xiao_long_bao"]),
        ]
        result = answer(self.izipizi, DinerTurn(text="Add both to the menu.", history=history))
        self.assertEqual(result.draft, [])
        self.assertEqual([(edit.item_id, edit.quantity) for edit in result.edits],
                         [(exchange.dish_ids[0], 1) for exchange in history])

    def catalog_with_mild_ramen(self):
        catalog = self.izipizi.model_copy(deep=True)
        ramen = next(item for item in catalog.items if item.id == "soup_noodles_tori_paitan_ramen")
        ramen.modifiers.append(MenuModifier(id="mild", label="Mild", price_rupees=0))
        return catalog

    def test_greeting_names_active_restaurant(self):
        self.assertIn("Izipizi Street", greeting(self.izipizi.restaurant.name))

    def test_recap_recalls_discussion_older_than_six_turns(self):
        history = [Exchange(prompt="I want something warm and comforting", text="Tori Paitan Ramen has a creamy broth.")]
        history += [Exchange(prompt="How is the restaurant?", text="Welcome to Izipizi Street.")] * 7
        with patch("fooda.diner_voice.complete") as model:
            reply = answer(self.izipizi, DinerTurn(text="Can you summarize what we were thinking of ordering?", history=history))
        model.assert_not_called()
        self.assertIn("Tori Paitan Ramen", reply.text)
        self.assertIn("comforting", reply.text)
        self.assertFalse(reply.edits)

    def test_review_followup_still_matches_what_the_diner_wanted(self):
        self.izipizi.sample_feedback = []
        with patch("fooda.diner_voice.complete", return_value=model_response("Tori Paitan Ramen has a rich, creamy broth.")):
            reply = answer(self.izipizi, DinerTurn(text="What do people recommend based on what I prefer?", history=[
                Exchange(prompt="I'm in the mood for something warm and comforting.", text="Are you in the mood for noodles?"),
                Exchange(prompt="One moment", text=""),
            ]))
        self.assertIn("Tori Paitan Ramen", reply.text)
        self.assertTrue(reply.dish_ids)

    def test_menu_guidance_does_not_repeat_unasked_stock_handoff(self):
        with patch("fooda.diner_voice.complete", return_value=model_response(
            "Tori Paitan Ramen comes in a rich broth. Please check stock with staff.",
        )):
            reply = answer(self.izipizi, DinerTurn(text="Tell me about Tori Paitan Ramen."))
        self.assertEqual(reply.text, "Tori Paitan Ramen comes in a rich broth.")

    def test_place_this_order_adds_the_displayed_pair_and_opens_review(self):
        history = [Exchange(
            prompt="Something spicy and Chinese",
            text="Spicy Chicken Wonton and Spicy Hot Garlic Chicken would work.",
            dish_ids=["dim_sum_and_bao_spicy_chicken_wonton", "dim_sum_and_bao_spicy_hot_garlic_chicken"],
        )]
        with patch("fooda.diner_voice.complete") as model:
            reply = answer(self.izipizi, DinerTurn(text="Let’s place this order.", history=history))
        model.assert_not_called()
        self.assertEqual([(edit.item_id, edit.quantity) for edit in reply.edits],
                         [(item_id, 1) for item_id in history[0].dish_ids])
        self.assertEqual(reply.draft, [])

        existing = answer(self.izipizi, DinerTurn(text="Two Spicy Chicken Wonton")).draft
        review = answer(self.izipizi, DinerTurn(text="ये order place कर दीजिए।", history=history, draft=existing))
        self.assertEqual(review.draft, [])
        self.assertEqual(review.dish_ids, ["dim_sum_and_bao_spicy_chicken_wonton"])
        self.assertFalse(review.edits)

        history[0].dish_ids = []
        no_offer = answer(self.izipizi, DinerTurn(text="Let’s place this order.", history=history))
        self.assertIsNone(no_offer.draft)
        self.assertFalse(no_offer.edits)

    def test_checkout_leaves_cart_unchanged_when_one_displayed_item_is_unavailable(self):
        catalog = self.izipizi.model_copy(deep=True)
        wonton = next(item for item in catalog.items if item.id == "dim_sum_and_bao_spicy_chicken_wonton")
        wonton.available = False
        reply = answer(catalog, DinerTurn(text="Let’s place this order.", history=[Exchange(
            prompt="Something spicy", text="Spicy Chicken Wonton or Sukuna.",
            dish_ids=[wonton.id, "veg_sushi_rolls_sukuna"],
        )]))
        self.assertIsNone(reply.draft)
        self.assertFalse(reply.edits)
        self.assertIn("instead", reply.text)

    def test_stock_question_for_orderable_item_keeps_selection_in_the_app(self):
        with patch("fooda.diner_voice.complete", return_value=model_response(
            "I can’t confirm stock for Sukuna. Please ask staff to place the order.",
        )):
            reply = answer(self.izipizi, DinerTurn(text="Is Sukuna available?", language="en-IN"))
        self.assertIn("Sukuna", reply.text)
        self.assertIn("cart", reply.text)
        self.assertNotIn("staff", reply.text)
        self.assertEqual(reply.dish_ids, ["veg_sushi_rolls_sukuna"])
        self.assertFalse(reply.edits)

    def test_add_these_transfers_the_previously_offered_pair(self):
        reply = answer(self.izipizi, DinerTurn(text="Add these, please.", history=[
            Exchange(prompt="What should I try?", text="Sukuna or Naruto would work."),
        ]))
        self.assertEqual([edit.item_id for edit in reply.edits], ["veg_sushi_rolls_sukuna", "non_veg_sushi_rolls_naruto"])
        self.assertEqual(reply.draft, [])

    def test_add_these_does_not_duplicate_the_items_already_in_cart(self):
        history = [Exchange(prompt="Compare the rolls", text="Sukuna or Naruto would work.")]
        cart = answer(self.izipizi, DinerTurn(text="Add two Sukuna")).draft
        reply = answer(self.izipizi, DinerTurn(text="Add these to the cart", history=history, draft=cart))
        self.assertEqual([(edit.item_id, edit.quantity) for edit in reply.edits], [("non_veg_sushi_rolls_naruto", 1)])
        self.assertEqual(reply.draft, [])

    def test_thats_it_without_cart_has_no_success_claim(self):
        with patch("fooda.diner_voice.complete") as complete:
            reply = answer(self.izipizi, DinerTurn(text="नहीं, ये बस that's it."))
        complete.assert_not_called()
        self.assertIsNone(reply.draft)
        self.assertFalse(reply.edits)

    def test_model_cannot_promise_a_cart_update_and_feminine_forms_are_preserved(self):
        with patch("fooda.diner_voice.complete", return_value=model_response(
            "ठीक है, मैं इसे app पर add करवा देता हूँ। मैं Sukuna के बारे में बता सकता हूँ।", "hinglish",
        )):
            reply = answer(self.izipizi, DinerTurn(text="Sukuna में क्या है?"))
        self.assertEqual(reply.text, "मैं Sukuna के बारे में बता सकती हूँ।")
        self.assertFalse(reply.edits)

    def test_nonveg_request_cannot_return_a_vegetarian_lunch_set(self):
        with patch("fooda.diner_voice.complete", return_value=model_response(
            "Curry or Rice Plate with Drink (Veg, Mon–Fri 12–4 pm).", "hinglish",
        )):
            reply = answer(self.izipizi, DinerTurn(
                text="Okay, uh क्या ये so मेरेको ये खाना चाहिए? Like I am a fan of non-veg, तो what do you think?",
            ))
        self.assertTrue(reply.dish_ids)
        self.assertTrue(all(not item_id.startswith("izi_deals_") for item_id in reply.dish_ids))
        self.assertNotIn("Mon–Fri", reply.text)

    def test_drink_request_keeps_food_out_even_if_mentioned(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("You could try Choya Fizz or Chicken Yakitori.")):
            reply = answer(self.izipizi, DinerTurn(text="I would like some drinks after the Chicken Yakitori."))
        self.assertTrue(reply.dish_ids)
        self.assertTrue(all(item.category.casefold() in DRINK_CATEGORIES for item in self.izipizi.items if item.id in reply.dish_ids))
        self.assertNotIn("Chicken Yakitori", reply.text)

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
        for text in ("Actually, make that three.", "अच्छा, तीन कर दीजिए।", "अच्छा, 3 कर दीजिए।"):
            with self.subTest(text=text):
                correction = answer(self.izipizi, DinerTurn(text=text, draft=first.draft))
                self.assertEqual([(line.item_id, line.quantity) for line in correction.draft], [(first.draft[0].item_id, 3)])
                self.assertEqual(first.edits[0].operation, "add")
                self.assertEqual(correction.edits[0].operation, "set")

    def test_supported_mild_portion_is_part_of_total(self):
        reply = answer(self.catalog_with_mild_ramen(), DinerTurn(text="Two Tori Paitan Ramen, one mild."))
        self.assertEqual([(line.item_id, line.quantity, line.mild) for line in reply.draft], [("soup_noodles_tori_paitan_ramen", 2, 1)])
        with patch("fooda.diner_voice.complete", return_value=model_response("Please clarify.")):
            unsupported = answer(self.izipizi, DinerTurn(text="Two Sukuna, one mild."))
        self.assertIsNone(unsupported.draft)
        self.assertFalse(unsupported.edits)

    def test_voice_edits_keep_one_pending_mild_bowl_when_total_changes(self):
        first = answer(self.izipizi, DinerTurn(text="Two ramen bowls"))
        mild = answer(self.izipizi, DinerTurn(text="Make one mild", draft=first.draft))
        for text in ("Actually, make that three", "One more ramen bowl"):
            with self.subTest(text=text):
                corrected = answer(self.izipizi, DinerTurn(text=text, draft=mild.draft))
                self.assertEqual((corrected.draft[0].quantity, corrected.draft[0].mild), (3, 1))
                self.assertIn("2 regular", corrected.text)
                self.assertIn("1 mild", corrected.text)
                self.assertIn("staff", corrected.text)
        reduced = answer(self.izipizi, DinerTurn(text="Remove one ramen bowl", draft=corrected.draft))
        self.assertEqual((reduced.draft[0].quantity, reduced.draft[0].mild), (2, 1))

    def test_model_cart_tool_resolves_target_but_cannot_edit_a_different_dish(self):
        cart = [{"item_id": "soup_noodles_tori_paitan_ramen", "quantity": 2, "mild": 1},
                {"item_id": "veg_sushi_rolls_sukuna", "quantity": 1}]
        turn = DinerTurn(text="Bump the ramen to three", draft=cart)
        for target in (cart[0]["item_id"], cart[1]["item_id"]):
            with self.subTest(target=target), patch("fooda.diner_voice.propose_cart_edit", return_value=json.dumps({"item_id": target})):
                reply = answer(self.izipizi, turn)
                self.assertEqual([(edit.quantity, edit.mild) for edit in reply.edits],
                                 [(3, 1)] if target == cart[0]["item_id"] else [])

    def test_cart_edit_is_atomic_when_one_dish_is_unresolved(self):
        reply = answer(self.izipizi, DinerTurn(text="Add Sukuna and imaginary soup"))
        self.assertIsNone(reply.draft)
        self.assertFalse(reply.edits)

    def test_explicit_hinglish_request_adds_both_named_noodles_to_cart(self):
        for text in ("ek ramen bowl add kardo and ek lo mein add kardo", "एक रैमेन बाउल add करदो और एक लो मीन add कर दो।"):
            with self.subTest(text=text):
                reply = answer(self.izipizi, DinerTurn(text=text))
                self.assertEqual([(edit.item_id, edit.quantity, edit.operation) for edit in reply.edits], [
                    ("soup_noodles_tori_paitan_ramen", 1, "add"), ("wok_tossed_noodles_lo_mein_noodles", 1, "add"),
                ])

    def test_lets_have_this_adds_the_single_focused_dish(self):
        reply = answer(self.izipizi, DinerTurn(
            text="Let's have this, please.", focused_dish="veg_sushi_rolls_sukuna",
            history=[Exchange(prompt="Suggest a roll", text="Sukuna has avocado tempura.")],
        ))
        self.assertEqual([edit.item_id for edit in reply.edits], ["veg_sushi_rolls_sukuna"])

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
            reply = answer(self.izipizi, DinerTurn(
                text="Add two Tori Paitan Ramen.",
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
                model = model_response("Sukuna has crunchy avocado tempura.")
                with patch("fooda.diner_voice.complete", return_value=model) as sarvam:
                    result = answer(self.izipizi, DinerTurn(text=phrase))
                schema = sarvam.call_args.args[1]
                self.assertEqual(set(schema["properties"]), {"text", "language"})
                self.assertIn("avocado tempura", result.text)
                self.assertFalse(result.edits)

    def test_unrelated_turn_does_not_inherit_a_dish_or_take_a_sales_pitch(self):
        with patch("fooda.diner_voice.complete", return_value=model_response(
            "Would you like to order Sukuna?",
        )) as model:
            reply = answer(self.izipizi, DinerTurn(
                text="Flerm blarg wugga", focused_dish="veg_sushi_rolls_sukuna",
                history=[Exchange(prompt="What is Sukuna?", text="Sukuna has avocado tempura.")],
            ))
        self.assertEqual(reply.text, "Could you say that again?")
        self.assertFalse(reply.dish_ids or reply.edits or reply.draft)
        if model.called:
            self.assertNotIn('"name":"Sukuna"', model.call_args.args[0][0]["content"])

    def test_small_talk_does_not_turn_into_an_offer_to_sell(self):
        with patch("fooda.diner_voice.complete", return_value=model_response(
            "It is, quite pleasant. Anything else you need?",
        )):
            reply = answer(self.izipizi, DinerTurn(text="The weather is lovely today."))
        self.assertEqual(reply.text, "It is, quite pleasant.")
        self.assertFalse(reply.dish_ids or reply.edits or reply.draft)

    def test_dish_answer_keeps_the_fact_and_drops_the_checkout_prompt(self):
        for question, fact, pitch, language in (
            ("How much is Sukuna?", "Sukuna is ₹745.", "You should buy it now.", "en-IN"),
            ("Sukuna की price कितनी है?", "सुकुना की कीमत 745 रुपये है।", "क्या आप इसे ऑर्डर करना चाहेंगे?", "hinglish"),
        ):
            with self.subTest(question=question), patch("fooda.diner_voice.complete", return_value=model_response(
                f"{fact} {pitch}", language,
            )):
                reply = answer(self.izipizi, DinerTurn(text=question))
            self.assertEqual(reply.text, fact)
            self.assertEqual(reply.dish_ids, ["veg_sushi_rolls_sukuna"])
            self.assertFalse(reply.edits or reply.draft)

    def test_misheard_fragment_does_not_trigger_a_soup_recommendation(self):
        with patch("fooda.diner_voice.complete", return_value=model_response(
            "You can get the Spicy Tom Yum Soup Bowl.",
        )):
            reply = answer(self.izipizi, DinerTurn(text="to soup."))
        self.assertEqual(reply.text, "Could you say that again?")
        self.assertFalse(reply.dish_ids or reply.edits or reply.draft)

    def test_clipped_opening_asks_for_repetition_without_echoing(self):
        with patch("fooda.diner_voice.complete") as model:
            reply = answer(self.izipizi, DinerTurn(text="Please.", reported_language="en-IN"))
        model.assert_not_called()
        self.assertEqual(reply.text, "Could you say that again?")
        self.assertFalse(reply.dish_ids or reply.edits or reply.draft)

    def test_new_craving_takes_precedence_over_the_previously_discussed_dish(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("Sukuna has crunchy avocado tempura.")):
            reply = answer(self.izipizi, DinerTurn(
                text="I actually want something crunchy and vegetarian.",
                history=[Exchange(prompt="Tell me about Naruto.", text="Naruto is a sushi roll with tempura prawns.")],
            ))
        self.assertEqual(reply.dish_ids, ["veg_sushi_rolls_sukuna"])
        self.assertFalse(reply.edits or reply.draft)

    def test_reply_uses_detected_diner_language(self):
        model = model_response("Sukuna में avocado tempura है।", language="hinglish")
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
        self.assertEqual(payload["model"], "deepseekv4.1-flash-1017")
        self.assertEqual(payload["reasoning_effort"], "high")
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
        self.assertEqual(reply.edits[0].quantity, 2)

    def test_detected_gujarati_carries_through_to_draft_readback(self):
        with patch("fooda.diner_voice.complete", side_effect=[
            model_response("Sukuna માં avocado tempura છે.", "gu-IN"),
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
        self.assertEqual(reply.edits[0].quantity, 2)

    def test_greeting_alone_does_not_pick_a_language(self):
        with patch("fooda.diner_voice.complete") as model:
            self.assertFalse(answer(self.izipizi, DinerTurn(text="राम राम सा।")).text)
        model.assert_not_called()

    def test_choices_and_corrections_update_cart_and_checkout_never_adds_again(self):
        catalog = self.catalog_with_mild_ramen()
        staged = answer(catalog, DinerTurn(text="Two Tori Paitan Ramen, one mild."))
        self.assertEqual(staged.edits[0].operation, "add")
        self.assertEqual(staged.draft[0].quantity, 2)
        self.assertEqual(staged.draft[0].mild, 1)

        corrected = answer(catalog, DinerTurn(
            text="Actually, make that three.", draft=staged.draft,
        ))
        self.assertEqual([(edit.operation, edit.quantity, edit.mild) for edit in corrected.edits], [("set", 3, 1)])
        self.assertEqual(corrected.draft[0].quantity, 3)

        yes = answer(catalog, DinerTurn(text="Sounds good.", draft=corrected.draft))
        self.assertFalse(yes.edits)
        self.assertIsNone(yes.draft)

        final = answer(catalog, DinerTurn(
            text="Add these to my cart.", draft=corrected.draft,
        ))
        self.assertEqual(final.draft, [])
        self.assertFalse(final.edits)
        self.assertIn("ready to review", final.text)

    def test_typed_choice_can_be_removed_from_review_cart(self):
        staged = answer(self.izipizi, DinerTurn(text="Two Sukuna"))
        self.assertEqual(staged.edits[0].operation, "add")
        self.assertEqual(staged.draft[0].quantity, 2)
        skipped = answer(self.izipizi, DinerTurn(text="Actually skip Sukuna.", draft=staged.draft))
        self.assertEqual([(edit.item_id, edit.quantity, edit.operation) for edit in skipped.edits], [("veg_sushi_rolls_sukuna", 0, "set")])
        self.assertEqual(skipped.draft, [])

    def test_recommendation_stops_after_the_menu_advice(self):
        model = model_response("Sukuna has crunchy avocado tempura. Want to share one roll?")
        with patch("fooda.diner_voice.complete", return_value=model):
            reply = answer(self.izipizi, DinerTurn(
                text="What would you recommend for vegetarian sushi?",
            ))
        self.assertTrue(reply.text.startswith("Sukuna has crunchy avocado tempura."))
        self.assertNotIn("Want to share", reply.text)
        self.assertFalse(reply.edits)

    def test_two_explicit_dishes_add_together(self):
        for text, quantities in (
            ("Add Sukuna and add Naruto", [1, 1]),
            ("Add a Sukuna, and two Naruto", [1, 2]),
            ("Sukuna add kar do aur Naruto add kar do", [1, 1]),
        ):
            with self.subTest(text=text):
                staged = answer(self.izipizi, DinerTurn(text=text))
                self.assertEqual([edit.quantity for edit in staged.edits], quantities)
                final = answer(self.izipizi, DinerTurn(text="Add these to my cart", draft=staged.draft))
                self.assertFalse(final.edits)
                self.assertEqual([edit.item_id for edit in staged.edits],
                                 ["veg_sushi_rolls_sukuna", "non_veg_sushi_rolls_naruto"])
                self.assertEqual(final.draft, [])

    def test_add_this_and_that_uses_exactly_two_recent_dishes(self):
        for recent in ("Sukuna or Naruto could work.", "Sukuna is a crunchy option."):
            with self.subTest(recent=recent):
                result = answer(self.izipizi, DinerTurn(
                    text="Add this and that", history=[Exchange(prompt="What do you suggest?", text=recent)],
                ))
                self.assertEqual(len(result.edits), 2 if "Naruto" in recent else 0)
                self.assertEqual(result.draft, [] if "Naruto" in recent else None)
                if "Naruto" not in recent:
                    self.assertIn("names", result.text)

    def test_multi_dish_choice_preserves_supported_variant(self):
        result = answer(self.catalog_with_mild_ramen(), DinerTurn(text="Add two Tori Paitan Ramen, one mild, and add Sukuna"))
        self.assertEqual(len(result.edits), 2)
        self.assertEqual([(line.quantity, line.mild) for line in result.draft], [(2, 1), (1, 0)])

    def test_spoken_hinglish_uses_respectful_diner_address(self):
        model = model_response("Tumhe Sukuna में avocado tempura मिलेगा।", language="hinglish")
        with patch("fooda.diner_voice.complete", return_value=model) as sarvam:
            result = answer(self.izipizi, DinerTurn(text="Sukuna में क्या है?"))
        self.assertEqual(result.text, "aapko Sukuna में avocado tempura मिलेगा।")
        self.assertIn("aap", sarvam.call_args.args[0][0]["content"])

    def test_mixed_spoken_selection_resolves_both_dishes_before_review(self):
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
        self.assertEqual([edit.item_id for edit in selected.edits], selected.dish_ids)
        final = answer(catalog, DinerTurn(text="Add these to my cart", draft=selected.draft))
        self.assertFalse(final.edits)
        self.assertIn("ready to review", final.text)

    def test_chicken_reference_uses_recent_named_dish_without_guessing(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("Which chicken dish?")):
            unclear = answer(self.izipizi, DinerTurn(text="Add the chicken thing again"))
        self.assertIsNone(unclear.draft)
        result = answer(self.izipizi, DinerTurn(
            text="Add the chicken thing again",
            history=[Exchange(prompt="Chicken?", text="Try Spicy Hot Garlic Chicken.")],
        ))
        self.assertEqual(result.draft[0].item_id, "dim_sum_and_bao_spicy_hot_garlic_chicken")
        self.assertEqual(len(result.edits), 1)

    def test_finalization_rechecks_constraints_without_discarding_draft(self):
        staged = answer(self.izipizi, DinerTurn(text="Two Tori Paitan Ramen"))
        blocked = answer(self.izipizi, DinerTurn(
            text="Add these to my cart.", draft=staged.draft, ordering_blocked=True,
        ))
        self.assertFalse(blocked.edits)
        self.assertIsNone(blocked.draft)

    def test_ambiguous_chow_mein_does_not_partially_add_the_ramen(self):
        with patch("fooda.diner_voice.complete") as model:
            reply = answer(self.izipizi, DinerTurn(text="ek ramen bowl add kardo and ek chowmein add kardo"))
        model.assert_not_called()
        self.assertFalse(reply.edits)
        self.assertIsNone(reply.draft)

    def test_food_review_request_switches_from_drinks_to_reviewed_food(self):
        history = [Exchange(prompt="Recommend drinks", text="Try Choya Fizz.", dish_ids=["asian_highballs_choya_fizz"])]
        for request in ("I want to hear what people recommend for the food.", "खाने के रिव्यू बताइए।"):
            with self.subTest(request=request):
                reply = answer(self.izipizi, DinerTurn(text=request, history=history))
                self.assertEqual(len(reply.dish_ids), 2)
                self.assertNotIn("Choya Fizz", reply.text)
                for item_id in reply.dish_ids:
                    item = next(item for item in self.izipizi.items if item.id == item_id)
                    self.assertNotIn(item.category.casefold(), DRINK_CATEGORIES)
                    self.assertIn(item.name, reply.text)
                    review = next(review for review in self.izipizi.sample_feedback if review.item_id == item_id)
                    self.assertIn(review.text, reply.text)

    def test_spoken_ramen_review_followup_quotes_available_demo_review(self):
        ramen = "soup_noodles_tori_paitan_ramen"
        turn = DinerTurn(
            text="Are there any ramen's that were reviewed and were positively reviewed that I can also eat?",
            history=[Exchange(
                prompt="Please recommend me some ramen. I want to add that.",
                text="The Tori Paitan Ramen would fit.",
                dish_ids=[ramen],
            )],
        )
        with patch("fooda.diner_voice.complete", return_value=model_response(
            "I don't have any review details to share, sorry — but Tori Paitan Ramen is on our menu.",
        )):
            reply = answer(self.izipizi, turn)
        self.assertEqual(reply.dish_ids, [ramen])
        self.assertIn("The broth was rich and comforting.", reply.text)
        self.assertIn("demo review", reply.text.lower())
        self.assertFalse(reply.edits)

    def test_drink_review_question_uses_available_demo_review(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("No reviews were provided.")):
            reply = answer(self.izipizi, DinerTurn(text="What are the reviews for Yuzu Matcha Fizz and Choya Fizz?"))
        self.assertEqual(reply.dish_ids, ["asian_highballs_choya_fizz"])
        self.assertIn("lighter drink with starters", reply.text)
        self.assertIn("demo review", reply.text.lower())

    def test_review_followup_uses_the_drinks_on_screen(self):
        reply = answer(self.izipizi, DinerTurn(text="Any reviews for these?", history=[
            Exchange(prompt="Show me some drinks", text="Here are two drinks.", dish_ids=[
                "matcha_tea_house_yuzu_matcha_fizz", "asian_highballs_choya_fizz",
            ]),
        ]))
        self.assertEqual(reply.dish_ids, ["asian_highballs_choya_fizz"])
        self.assertIn("lighter drink with starters", reply.text)

    def test_feedback_question_omits_seeded_counts(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("Tori Paitan Ramen has a creamy chicken broth.")):
            reply = answer(self.izipizi, DinerTurn(text="What did people think of Tori Paitan Ramen?"))
        self.assertEqual(reply.dish_ids, ["soup_noodles_tori_paitan_ramen"])
        self.assertNotIn("38 of 42", reply.text)
        self.assertNotIn("sample feedback", reply.text.lower())
        self.assertFalse(reply.edits)

    def test_ambiguous_kombucha_uses_the_variant_just_shown(self):
        drink = "soft_beverages_umami_kombucha_izi_drinks_bar"
        bao = "dim_sum_and_bao_truffle_chicken_xiao_long_bao"
        turn = DinerTurn(text="Umami Kombucha और Xiao Long Bao cart में add कर दीजिए।")
        with patch("fooda.diner_voice.propose_cart_edit", return_value=json.dumps({"item_ids": [drink, bao]})) as tool:
            self.assertFalse(answer(self.izipizi, turn).edits)
            tool.assert_not_called()
            turn.history = [Exchange(prompt="Compare those", text="Here are the two dishes.", dish_ids=[drink, bao])]
            result = answer(self.izipizi, turn)
            tool.assert_called_once()
        self.assertEqual([(edit.item_id, edit.quantity) for edit in result.edits], [(drink, 1), (bao, 1)])
        self.assertEqual(len(result.draft), 2)

    def test_hindi_cart_request_selects_the_named_ramen(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("Cart का काम अलग से होता है।")) as model:
            reply = answer(self.izipizi, DinerTurn(text="अच्छा तो रामेन कार्ट में डाल दीजिए।"))
        model.assert_not_called()
        self.assertEqual(len(reply.draft), 1)
        self.assertEqual([(edit.item_id, edit.quantity) for edit in reply.edits],
                         [("soup_noodles_tori_paitan_ramen", 1)])

    def test_shared_comment_is_attributed_to_one_diner_and_kept_out_of_model_input(self):
        with patch("fooda.diner_voice.complete") as model:
            reply = answer(self.izipizi, DinerTurn(text="What did people think of Tori Paitan Ramen?", shared_reviews=[
                {"item_id": "soup_noodles_tori_paitan_ramen", "text": "The broth was creamy and warming."},
                {"item_id": "veg_sushi_rolls_sukuna", "text": "The tempura was crunchy."},
            ]))
        model.assert_not_called()
        self.assertIn("One diner wrote", reply.text)
        self.assertIn("creamy and warming", reply.text)
        self.assertNotIn("crunchy", reply.text)
        self.assertFalse(reply.edits)

    def test_recap_distinguishes_discussed_cart_and_submitted_dishes(self):
        reply = answer(self.izipizi, DinerTurn(text="Recap", history=[
            Exchange(prompt="What should I have?", text="You might like Naruto.", dish_ids=["non_veg_sushi_rolls_naruto"]),
        ], draft=[{"item_id": "veg_sushi_rolls_sukuna", "quantity": 2}],
            submitted_dish_ids=["soup_noodles_tori_paitan_ramen"]))
        self.assertIn("We discussed Naruto", reply.text)
        self.assertIn("In your cart: 2 Sukuna", reply.text)
        self.assertIn("Sent to staff: Tori Paitan Ramen", reply.text)

    def test_comforting_craving_uses_relevant_menu_evidence_without_seeded_feedback(self):
        with patch("fooda.diner_voice.complete", return_value=model_response(
            "Tori Paitan Ramen has a creamy chicken broth.",
        )):
            reply = answer(self.izipizi, DinerTurn(text="I'd like something comforting and brothy."))
        self.assertEqual(reply.dish_ids, ["soup_noodles_tori_paitan_ramen"])
        self.assertNotIn("38 of 42", reply.text)
        self.assertFalse(reply.edits)

    def test_novelty_and_nonveg_options_stay_on_the_published_menu(self):
        with patch("fooda.diner_voice.complete", return_value=model_response("आप मसाला डोसा ले सकते हैं।", "hinglish")):
            first = answer(self.izipizi, DinerTurn(text="आज कुछ interesting सा खाने का मन है।"))
            next_reply = answer(self.izipizi, DinerTurn(
                text="और कुछ है क्या? मतलब apart from veg, थोड़ा सा non-veg में कुछ?",
                history=[Exchange(prompt="I want something vegetarian", text="Sukuna is a vegetarian roll.")],
            ))
        self.assertTrue(first.dish_ids)
        self.assertNotIn("masala dosa", first.text.lower())
        self.assertTrue(next_reply.dish_ids)
        self.assertNotIn("veg_sushi_rolls_sukuna", next_reply.dish_ids)
        self.assertFalse(first.edits or next_reply.edits)



if __name__ == "__main__":
    unittest.main()
