import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, PropertyMock, patch

from livekit.agents import Agent, llm
from livekit.plugins import sarvam

from fooda.catalog import load_fixture
from fooda.voice_menu import select_voice_menu, voice_menu_json
from fooda.voice_smoke import create_agent, create_session, entrypoint


class VoiceTurnTests(unittest.IsolatedAsyncioTestCase):
    async def test_izipizi_craving_passes_only_relevant_grounded_menu_facts(self):
        context = llm.ChatContext.empty()
        for message in ("मुझे Ramen खाने का मन हो रहा है।", "थोडीशी म्हणजे soupy, creamy.",
                        "Not too spicy but hot creamy थोड़ी सी ऐसी चाहिए but Asian."):
            context.add_message(role="user", content=message)

        async def inspect_context(_agent, model_context, *_args):
            facts = model_context.items[-1].text_content
            self.assertLess(len(facts.encode()), 6500)
            self.assertIn("Soba Noodles Soup", facts)
            self.assertIn("miso oat milk broth", facts)
            self.assertIn("Tori Paitan Ramen", facts)
            self.assertIn("fish cake", facts)
            self.assertNotIn("Char Sui Pork Bao", facts)
            yield "I can suggest Soba Noodles Soup."

        with (
            patch.dict(os.environ, {"FOODA_VOICE_LANGUAGE": "hinglish", "FOODA_CATALOG": "izipizi"}),
            patch.object(Agent.default, "llm_node", side_effect=inspect_context),
        ):
            self.assertTrue([part async for part in create_agent().llm_node(context, [], None)])

    async def test_fish_exclusion_recommends_only_with_staff_caveat(self):
        turns = [
            "मुझे Ramen खाने का मन हो रहा है।", "थोडीशी म्हणजे soupy, creamy.",
            "I don't want fish in it.", "Not too spicy but hot creamy थोड़ी सी ऐसी चाहिए but Asian.",
        ]
        catalog = load_fixture("izipizi")
        items, conflicts = select_voice_menu(catalog, turns)
        self.assertNotIn("Tori Paitan Ramen", {item.name for item in items})
        self.assertIn({"name": "Tori Paitan Ramen", "listed_ingredient": "fish cake"}, conflicts)
        reply, calls = await self.run_turn(turns, language="hinglish", catalog="izipizi")
        self.assertEqual(calls, 0)
        self.assertIn("Soba Noodles Soup", reply)
        self.assertIn("miso oat milk broth", reply)
        self.assertIn("staff", reply)

    async def test_menu_search_is_bounded_and_prefers_the_named_dish(self):
        catalog = load_fixture("izipizi")
        result = json.loads(voice_menu_json(catalog, *select_voice_menu(catalog, ["How much is chicken ramen?"])))
        self.assertEqual(result["matching_items"][0]["name"], "Tori Paitan Ramen")
        self.assertIn("chicken ramen", result["matching_items"][0]["aliases"])
        self.assertEqual(result["matching_items"][0]["price_rupees"], "645.00")
        self.assertLessEqual(len(result["matching_items"]), 6)
        self.assertNotIn("Izi Bia Ho", str(result["matching_items"]))

    async def test_named_queries_ground_the_console_turn_before_the_model(self):
        queries = (
            ("How much is Sukuna?", "exact"),
            ("Sakuna की price?", "fuzzy"),
            ("सुकुना कितने का है?", "hindi"),
        )
        for query, match_type in queries:
            with self.subTest(query=query), patch.dict(os.environ, {
                "FOODA_VOICE_LANGUAGE": "hinglish", "FOODA_CATALOG": "izipizi",
            }):
                agent = create_agent()
                context = llm.ChatContext.empty()
                context.add_message(role="user", content=query)

                async def inspect_context(_agent, model_context, tools, _settings):
                    data = json.loads(model_context.items[-1].text_content.split("Menu facts: ")[1])
                    items = data["matching_items"]
                    self.assertEqual([(item["name"], item["name_match"], item["price_rupees"]) for item in items],
                                     [("Sukuna", match_type, "745.00")])
                    self.assertEqual(tools, [])
                    yield "Sukuna, 745 rupees."

                with patch.object(Agent.default, "llm_node", side_effect=inspect_context):
                    self.assertEqual([part async for part in agent.llm_node(context, agent.tools, None)],
                                     ["Sukuna, 745 rupees."])

    async def test_registered_search_menu_tool_respects_catalog_and_diner_constraints(self):
        history = llm.ChatContext.empty()
        history.add_message(role="user", content="How much is Sukana?")
        context = SimpleNamespace(session=SimpleNamespace(history=history))
        tool, = create_agent().tools

        with patch.dict(os.environ, {"FOODA_CATALOG": "izipizi"}):
            for query in ("Sukuna", "Sukana", "सुकुना"):
                with self.subTest(query=query):
                    result = json.loads(await tool(context, query))
                    self.assertEqual([item["name"] for item in result["matching_items"]], ["Sukuna"])
            self.assertLessEqual(len(json.loads(await tool(context, "dim sum"))["matching_items"]), 3)
            history.add_message(role="user", content="I don't eat chicken.")
            result = json.loads(await tool(context, "Chicken is fine. Tori Paitan Ramen"))
            self.assertEqual(result["matching_items"], [])

        with patch.dict(os.environ, {"FOODA_CATALOG": "demo"}):
            self.assertEqual(json.loads(await tool(context, "Sukuna"))["matching_items"], [])

    async def test_unresolved_turn_exposes_search_tool_once(self):
        context = llm.ChatContext.empty()
        context.add_message(role="user", content="What is Suknax?")
        with patch.dict(os.environ, {"FOODA_CATALOG": "izipizi", "FOODA_VOICE_LANGUAGE": "en-IN"}):
            agent = create_agent()

            async def inspect_context(_agent, _context, tools, _settings):
                yield str(len(tools))

            with patch.object(Agent.default, "llm_node", side_effect=inspect_context):
                self.assertEqual([part async for part in agent.llm_node(context, agent.tools, None)], ["1"])
                context.items.append(llm.FunctionCallOutput(
                    name="search_menu", call_id="lookup", output="{}", is_error=False,
                ))
                self.assertEqual([part async for part in agent.llm_node(context, agent.tools, None)], ["0"])

    async def test_vegetarian_dim_sum_preference_survives_a_follow_up(self):
        catalog = load_fixture("izipizi")
        turns = [
            "खाने में क्या-क्या available है? Like मेरा थोड़ा सा आज dim sims और ये वाला खाने का मन है, "
            "but मैं vegetarian हूँ। लेकिन but मुझे उसमें कुछ पालक पत्ती और ये सब नहीं चाहिए। "
            "थोड़ा सा corn-won बढ़िया होता है।",
            "अच्छा ठीक है ठीक है मुझे recommend करो कि मैं क्या खाऊँ मतलब।",
        ]
        for length in (1, 2):
            items, _ = select_voice_menu(catalog, turns[:length])
            self.assertEqual(items[0].name, "Crystal Vegetable Dimsum")
            self.assertTrue(all({"vegetarian", "vegan"} & set(item.attributes) for item in items))
            self.assertTrue(all(item.category == "Dim Sum and Bao" for item in items))
        reply, calls = await self.run_turn(turns[:1], language="hinglish", catalog="izipizi")
        self.assertEqual(calls, 0)
        self.assertIn("Crystal Vegetable Dimsum", reply)
        self.assertIn("पालक नहीं लिखा है", reply)
        self.assertIn("staff", reply)

    async def test_an_exact_soup_alias_excludes_unrelated_prawn_dishes(self):
        catalog = load_fixture("izipizi")
        items, _ = select_voice_menu(
            catalog, ["Tom Yum Soup में prawns add करने का कितना है?"],
            "How about Silken Tofu Carpaccio?",
        )
        self.assertEqual([item.name for item in items], ["Spicy Tom Yum Soup Bowl"])
        self.assertEqual(next(m.price_rupees for m in items[0].modifiers if m.id == "add_prawns"), 50)

    async def test_whisky_category_excludes_preceding_dim_sum_results(self):
        catalog = load_fixture("izipizi")
        turns = ["मुझे dim sim recommend करो।", "कुछ whisky-wisky है क्या कुछ?"]
        items, _ = select_voice_menu(catalog, turns, "Try Crystal Vegetable Dimsum.")
        self.assertTrue(items)
        self.assertEqual({item.category for item in items}, {"Whiskey"})

    async def test_unmatched_named_soju_does_not_return_generic_soju(self):
        catalog = load_fixture("izipizi")
        for turn in ("Sojo Mamuang है क्या? Soju Mom कैसा होता है वो?", "ठीक है, Ginger Soju कर देते हैं।"):
            with self.subTest(turn=turn):
                items, _ = select_voice_menu(catalog, [turn], "Try Jinro Soju Original.")
                self.assertEqual(items, [])
        items, _ = select_voice_menu(catalog, ["Soju Umami है क्या?"])
        self.assertEqual([item.name for item in items], ["Soju Umami Kombucha"])

    async def test_request_to_stop_repeating_does_not_generate_another_menu_readback(self):
        reply, calls = await self.run_turn(
            ["Okay. Shiro Miso Soup Bowl, Silken Tofu Carpaccio, Laarb Gai, Izi Ceviche.",
             "अरे ये तो मुझे पता है। बार-बार menu repeat मत करो।"],
            language="hinglish", catalog="izipizi", previous_reply="Shiro Miso Soup Bowl and Silken Tofu Carpaccio.",
        )
        self.assertEqual(calls, 0)
        self.assertNotIn("Soup", reply)

    async def test_spoken_udon_readback_and_prep_time_have_no_extra_labels(self):
        reply, calls = await self.run_turn(
            ["मुझे Ramen खाने का मन हो रहा है।", "I don't want fish in it.",
             "Udon वाले lock कर देते हैं। और सुनो, ये कितना time लगेगा दोनों को बनने में, ये बता सकते हो?"],
            language="hinglish", catalog="izipizi",
        )
        self.assertEqual((reply, calls), ("Homemade Udon का एक portion। Prep time staff बता पाएँगे।", 0))

    async def run_turn(
        self, messages: list[str], language: str = "rajasthani", catalog: str = "demo",
        previous_reply: str | None = None,
    ) -> tuple[str, int]:
        context = llm.ChatContext.empty()
        for index, message in enumerate(messages):
            if previous_reply and index == len(messages) - 1:
                context.add_message(role="assistant", content=previous_reply)
            context.add_message(role="user", content=message)

        async def choose_a_dish(*_args):
            yield "Smoky Chicken Ramen"

        with (
            patch.dict(os.environ, {"FOODA_VOICE_LANGUAGE": language, "FOODA_CATALOG": catalog}),
            patch.object(Agent.default, "llm_node", side_effect=choose_a_dish) as model,
        ):
            reply = "".join([part async for part in create_agent().llm_node(context, [], None)])
        return reply, model.call_count

    async def test_wait_cannot_generate_a_dish(self):
        self.assertEqual(await self.run_turn(["1 minute, मैं सोच रहा हूँ।"]), ("", 0))

    async def test_hesitation_does_not_restart_a_recommendation(self):
        for filler in ("Uh.", "Um.", "अह।", "Hmm, uh."):
            with self.subTest(filler=filler):
                self.assertEqual(await self.run_turn(
                    ["Can you recommend something?", filler],
                    language="hinglish", previous_reply="You could try a ramen bowl.",
                ), ("", 0))

    async def test_finalization_gives_staff_handoff_without_a_second_confirmation(self):
        reply, calls = await self.run_turn(
            ["हाँ, final करते हैं।"], language="hinglish",
            previous_reply="Crystal Vegetable Dimsum और Tori Paitan Ramen।",
        )
        self.assertEqual(calls, 0)
        self.assertIn("staff", reply)
        self.assertNotIn("?", reply)

    async def test_yes_with_a_portion_question_is_still_a_menu_turn(self):
        _, calls = await self.run_turn(
            ["हाँ, क्या ये दो लोगों के लिए enough होगा?"], language="hinglish",
            previous_reply="Crystal Vegetable Dimsum और Tori Paitan Ramen।",
        )
        self.assertEqual(calls, 1)

    async def test_browsing_reply_keeps_recommendation_and_filters_streamed_sales_question(self):
        chat = llm.ChatContext.empty()
        chat.add_message(role="user", content="What would be good to try?")
        with patch.dict(os.environ, {"FOODA_CATALOG": "izipizi", "FOODA_VOICE_LANGUAGE": "hinglish"}):
            agent = create_agent()

            async def suggest(_agent, model_context, *_args):
                facts = json.loads(model_context.items[-1].text_content.split("Menu facts: ")[1])
                self.assertNotIn("price_rupees", json.dumps(facts))
                self.assertEqual(facts["demo_feedback"][0]["dish"], "Bali Bowl")
                self.assertEqual(facts["demo_feedback"][0]["kind"], "seeded_feedback")
                self.assertLessEqual(len(facts["demo_feedback"]), 2)
                for text in ("अच्छा, शायद आपको Bali Bowl पसंद आए। ", "दोनों में से कौन-", "सा लेना चाहेंगे?"):
                    yield llm.ChatChunk(id="reply", delta=llm.ChoiceDelta(content=text))

            with patch.object(Agent.default, "llm_node", side_effect=suggest):
                reply = "".join([part async for part in agent.llm_node(chat, agent.tools, None)])
                self.assertEqual(reply.strip(), "अच्छा, शायद आपको Bali Bowl पसंद आए।")

    async def test_browsing_still_allows_an_ambiguous_name_clarification(self):
        chat = llm.ChatContext.empty()
        chat.add_message(role="user", content="What is that ramen?")
        with patch.dict(os.environ, {"FOODA_CATALOG": "izipizi", "FOODA_VOICE_LANGUAGE": "en-IN"}):
            agent = create_agent()

            async def clarify(*_args):
                yield "Which ramen did you mean?"

            with patch.object(Agent.default, "llm_node", side_effect=clarify):
                self.assertEqual([part async for part in agent.llm_node(chat, agent.tools, None)],
                                 ["Which ramen did you mean?"])

    async def test_menu_payload_only_includes_relevant_demo_notes_and_requested_prices(self):
        catalog = load_fixture("izipizi")
        items, conflicts = select_voice_menu(catalog, ["Tori Paitan Ramen suggest करो"])
        data = json.loads(voice_menu_json(
            catalog, items, conflicts, include_prices=False, include_demo_feedback=True,
        ))
        self.assertEqual([note["dish"] for note in data["demo_feedback"]], ["Tori Paitan Ramen"])
        note, = data["demo_feedback"]
        self.assertEqual((note["would_recommend"], note["responses"]), (38, 42))
        self.assertNotIn("price_rupees", json.dumps(data))
        plain = json.loads(voice_menu_json(catalog, items, conflicts))
        self.assertIn("price_rupees", plain["matching_items"][0])
        self.assertNotIn("demo_feedback", plain)

    async def test_review_follow_up_gets_counts_for_the_matching_dish(self):
        chat = llm.ChatContext.empty()
        chat.add_message(role="user", content="What is Soba Noodles Soup?")
        chat.add_message(role="assistant", content="It's soba in a miso oat milk broth.")
        chat.add_message(role="user", content="और लोग क्या बोल रहे हैं कि लोगों ने कुछ try किया हो?")
        with patch.dict(os.environ, {"FOODA_CATALOG": "izipizi", "FOODA_VOICE_LANGUAGE": "hinglish"}):
            agent = create_agent()

            async def suggest(_agent, model_context, *_args):
                facts = json.loads(model_context.items[-1].text_content.split("Menu facts: ")[1])
                note, = facts["demo_feedback"]
                self.assertEqual((note["dish"], note["would_recommend"], note["responses"]),
                                 ("Soba Noodles Soup", 30, 34))
                yield "34 में से 30 ने इसे recommend किया।"

            with patch.object(Agent.default, "llm_node", side_effect=suggest):
                self.assertEqual([part async for part in agent.llm_node(chat, agent.tools, None)],
                                 ["34 में से 30 ने इसे recommend किया।"])

    def test_turn_end_and_playback_interruption_use_separate_thresholds(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("fooda.voice_smoke.AgentSession") as session,
            patch("fooda.voice_smoke.silero.VAD.load"),
            patch("fooda.voice_smoke.sarvam.STT"),
            patch("fooda.voice_smoke.sarvam.LLM"),
            patch("fooda.voice_smoke.sarvam.TTS"),
        ):
            create_session()
        handling = session.call_args.kwargs["turn_handling"]
        self.assertEqual(handling["endpointing"]["min_delay"], 0.9)
        self.assertEqual(handling["interruption"]["min_words"], 1)
        self.assertTrue(handling["interruption"]["resume_false_interruption"])

    async def test_quantity_without_dish_asks_which_dish(self):
        for phrase in ("म्हाने दो कटोरा।", "बहाने दो। कटोरा।", "I'd like two bowls"):
            with self.subTest(phrase=phrase):
                reply, calls = await self.run_turn([phrase])
                self.assertEqual(calls, 0)
                self.assertIn("कुणसी डिश", reply)

    async def test_quantity_after_named_dish_keeps_context(self):
        self.assertEqual(await self.run_turn(["Smoky Chicken Ramen", "दो कटोरा"]), ("Smoky Chicken Ramen", 1))

    async def test_explicit_recommendation_can_reach_model(self):
        self.assertEqual(await self.run_turn(["Which dish would you recommend?"]), ("Smoky Chicken Ramen", 1))

    async def test_declining_chicken_recommends_dishes_from_izipizi(self):
        for phrase in (
            "Main toh chicken nahi khata hoon, hai na? Kuch aur recommend karo.",
            "मैं तो चिकन नहीं खाता हूँ, है ना? कुछ और recommend करो।",
            "मैं तो chicken नहीं खाता हूँ, है ना? कुछ और recommend करो।",
            "म्हूं चिकन कोनी खातो। कोई दूजी डिश बताओ सा।",
        ):
            with self.subTest(phrase=phrase):
                reply, calls = await self.run_turn(
                    ["Tori Paitan Ramen है क्या?", phrase], catalog="izipizi",
                )
                self.assertEqual(calls, 0)
                self.assertIn("Spicy Tom Yum Soup Bowl", reply)
                self.assertIn("स्टाफ", reply)
                self.assertNotIn("Ramen", reply)

    async def test_declining_chicken_applies_to_a_later_recommendation(self):
        reply, calls = await self.run_turn(
            ["Main chicken nahi khata hoon.", "Kuch aur recommend karo."], catalog="izipizi",
        )
        self.assertEqual(calls, 0)
        self.assertIn("Spicy Tom Yum Soup Bowl", reply)

    async def test_another_recommendation_skips_already_suggested_dish(self):
        reply, calls = await self.run_turn(
            ["Main chicken nahi khata hoon. Kuch aur recommend karo.", "कुछ और recommend करो।"],
            catalog="izipizi", previous_reply="थां Spicy Tom Yum Soup Bowl ले सको सा।",
        )
        self.assertEqual(calls, 0)
        self.assertIn("Sweetcorn and Asparagus Soup", reply)
        self.assertNotIn("Spicy Tom Yum Soup Bowl", reply)

    async def test_reinstated_chicken_preference_allows_regular_recommendation(self):
        _, calls = await self.run_turn(
            ["Main chicken nahi khata hoon.", "Actually, chicken is fine. What do you recommend?"],
            catalog="izipizi",
        )
        self.assertEqual(calls, 1)

    async def test_wait_followed_by_a_correction_can_reach_model(self):
        self.assertEqual(await self.run_turn(["Wait, make it three."]), ("Smoky Chicken Ramen", 1))

    async def test_off_menu_add_cannot_choose_a_substitute(self):
        reply, calls = await self.run_turn(["Can you add a pizza?"], language="en-IN")
        self.assertEqual((reply, calls), ("I couldn't find that dish on the menu.", 0))

    async def test_named_menu_item_can_reach_model(self):
        self.assertEqual(await self.run_turn(["Can you add a chicken ramen?"], language="en-IN"),
                         ("Smoky Chicken Ramen", 1))

    async def test_allergy_question_goes_to_staff(self):
        reply, calls = await self.run_turn(["I have a peanut allergy. Is it safe?"], language="en-IN")
        self.assertIn("staff", reply)
        self.assertEqual(calls, 0)

    async def test_auto_session_opens_with_a_hinglish_restaurant_greeting(self):
        session = Mock(start=AsyncMock())
        with (
            patch.dict(os.environ, {"FOODA_VOICE_LANGUAGE": "auto"}),
            patch("fooda.voice_smoke.create_session", return_value=session),
        ):
            await entrypoint(SimpleNamespace(room=None))
        session.say.assert_called_once()
        self.assertIn("welcome", session.say.call_args.args[0])

    async def test_auto_greeting_does_not_trigger_a_fallback_voice(self):
        for greeting in ("Hi!", "राम राम सा।"):
            self.assertEqual(await self.run_turn([greeting], language="auto"), ("", 0))

    async def test_pinned_rajasthani_has_a_spoken_greeting(self):
        session = Mock(start=AsyncMock())
        with (
            patch.dict(os.environ, {"FOODA_VOICE_LANGUAGE": "rajasthani"}),
            patch("fooda.voice_smoke.create_session", return_value=session),
        ):
            await entrypoint(SimpleNamespace(room=None))
        session.say.assert_called_once()
        self.assertIn("राम राम", session.say.call_args.args[0])

    async def test_startup_reports_the_selected_menu(self):
        session = Mock(start=AsyncMock())
        with (
            patch.dict(os.environ, {"FOODA_CATALOG": "izipizi", "FOODA_VOICE_LANGUAGE": "auto"}),
            patch("fooda.voice_smoke.create_session", return_value=session),
            patch("builtins.print") as output,
        ):
            await entrypoint(SimpleNamespace(room=None))
        output.assert_any_call("FoodA menu: Izipizi Street", flush=True)

    def test_auto_selects_the_speaker_once(self):
        tts = Mock(spec=sarvam.TTS, model="bulbul:v4-flash")
        with (
            patch.dict(os.environ, {"FOODA_VOICE_LANGUAGE": "auto", "FOODA_SARVAM_TTS_SPEAKER": ""}),
            patch.object(Agent, "session", new_callable=PropertyMock, return_value=SimpleNamespace(tts=tts)),
        ):
            agent = create_agent()
            agent.select_language("दो chicken ramen चाहिए", "hi-IN")
            agent.select_language("Actually, make it three.", "en-IN")

        self.assertEqual(agent.language, "hinglish")
        tts.update_options.assert_called_once_with(target_language_code="hi-IN", speaker="simran_enhi_customer")
