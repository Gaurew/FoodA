import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from livekit.agents import Agent, llm

from fooda.voice_smoke import create_agent, entrypoint


class VoiceTurnTests(unittest.IsolatedAsyncioTestCase):
    async def run_turn(self, messages: list[str], language: str = "rajasthani") -> tuple[str, int]:
        context = llm.ChatContext.empty()
        for message in messages:
            context.add_message(role="user", content=message)

        async def choose_a_dish(*_args):
            yield "Smoky Chicken Ramen"

        with (
            patch.dict(os.environ, {"FOODA_VOICE_LANGUAGE": language}),
            patch.object(Agent.default, "llm_node", side_effect=choose_a_dish) as model,
        ):
            reply = "".join([part async for part in create_agent().llm_node(context, [], None)])
        return reply, model.call_count

    async def test_wait_cannot_generate_a_dish(self):
        self.assertEqual(await self.run_turn(["1 minute, मैं सोच रहा हूँ।"]), ("", 0))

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

    async def test_wait_followed_by_a_correction_can_reach_model(self):
        self.assertEqual(await self.run_turn(["Wait, make it three."]), ("Smoky Chicken Ramen", 1))

    async def test_auto_session_does_not_speak_before_it_picks_a_voice(self):
        session = Mock(start=AsyncMock())
        with (
            patch.dict(os.environ, {"FOODA_VOICE_LANGUAGE": "auto"}),
            patch("fooda.voice_smoke.create_session", return_value=session),
        ):
            await entrypoint(SimpleNamespace(room=None))
        session.say.assert_not_called()

    async def test_auto_greeting_does_not_trigger_a_fallback_voice(self):
        self.assertEqual(await self.run_turn(["Hi!"], language="auto"), ("", 0))
