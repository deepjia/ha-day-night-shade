"""Offline motion tests. No network or physical device is involved."""
import asyncio
import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components/day_night_shade"
package = ModuleType("shade")
package.DOMAIN = "day_night_shade"
package.__path__ = [str(ROOT)]
modules = {"shade": package}
for path in ("core", "exceptions", "helpers.entity", "helpers.event", "helpers.storage"):
    modules["homeassistant." + path] = ModuleType(path)
modules["homeassistant.core"].callback = lambda fn: fn
modules["homeassistant.exceptions"].HomeAssistantError = RuntimeError
modules["homeassistant.helpers.entity"].Entity = object
modules["homeassistant.helpers.entity"].DeviceInfo = dict
modules["homeassistant.helpers.event"].async_track_state_change_event = Mock()
modules["homeassistant.helpers.storage"].Store = Mock()
with patch.dict(sys.modules, modules):
    model = importlib.import_module("shade.model")
    Controller = importlib.import_module("shade.controller").Controller


class Geometry(unittest.TestCase):
    def test_all_percentages(self):
        for opening in range(101):
            for shade in range(101):
                middle = model.plan(opening, opening, shade)[0][1]
                self.assertTrue(opening <= middle <= 100)
                self.assertEqual(model.axis(model.axis(middle, True), True), middle)
                actual = model.measured(opening, middle, shade)
                self.assertLessEqual(abs(actual-shade)*(100-opening), 100)

    def test_presets(self):
        for vent in (5, 74, 95):
            for idx in range(5):
                opening, shade = model.preset(idx, vent)
                self.assertEqual(model.mode(opening, shade, vent), idx)
        self.assertEqual(model.mode(42, 35, 74), 5)
        self.assertEqual(model.plan(0, 74, 0), [("middle", 74), ("bottom", 74)])
        self.assertEqual(model.plan(74, 0, 50), [("bottom", 0), ("middle", 50)])

    def test_reject_invalid(self):
        for value in (-1, 101, "nan", True, "unknown"):
            with self.assertRaises(ValueError):
                model.percent(value)


class Commands(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.rails = {k: SimpleNamespace(state="open", attributes={"current_position": v})
                      for k, v in (("m", 100), ("b", 0))}
        self.send = AsyncMock()
        hass = SimpleNamespace(states=self.rails, services=SimpleNamespace(async_call=self.send))
        entry = SimpleNamespace(entry_id="test", options=dict(
            bottom="b", middle="m", memory=True, invert_middle=False, invert_bottom=False))
        self.c = Controller(hass, entry)
        self.c.store = Mock(async_load=AsyncMock(return_value=None), async_save=AsyncMock())
        await self.c.start()

    async def test_merge(self):
        await asyncio.gather(self.c.move(opening=20), self.c.move(shade=75))
        self.assertEqual([call.args[2]["position"] for call in self.send.await_args_list], [80,20])

    async def test_tilt_only_and_memory(self):
        await self.c.move(shade=55)
        self.assertEqual(self.send.await_args.args[2], {"entity_id":"m", "position":55})
        self.send.assert_awaited_once()
        self.rails["b"].attributes["current_position"] = 100
        self.c.refresh()
        self.assertEqual(self.c.shade, 55)
        await self.c.calibrate(61)
        self.send.assert_awaited_once()
        await self.c.close()
        self.c.store.async_load.return_value = self.c.store.async_save.await_args.args[0]
        restored = Controller(self.c.hass, self.c.entry)
        restored.store = self.c.store
        await restored.start()
        self.assertEqual(restored.shade, 61)

    async def test_stop(self):
        task = asyncio.create_task(self.c.move(opening=75))
        await asyncio.sleep(0)
        await self.c.stop()
        await task
        self.send.assert_awaited_once()
        self.assertEqual(self.send.await_args.args[1], "stop_cover")

    async def test_no_commit_on_error(self):
        self.send.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            await self.c.move(shade=60)
        self.assertEqual(self.c.shade, 50)

    async def test_unavailable(self):
        self.rails["b"].state = "unavailable"
        with self.assertRaises(RuntimeError):
            await self.c.move(shade=0)
        self.send.assert_not_awaited()

    async def test_real_feedback(self):
        self.c.cfg.update(memory=False, invert_middle=True)
        self.rails["m"].attributes["current_position"] = 30
        self.rails["b"].attributes["current_position"] = 40
        self.c.refresh()
        self.assertEqual(self.c.shade, 50)
        with self.assertRaises(RuntimeError):
            await self.c.calibrate(0)


class AdjustablePresets(unittest.TestCase):
    def test_independent_targets_and_recognition(self):
        for mixed in range(5, 96):
            for partial in (5, 50, 74, 95):
                self.assertEqual(model.preset(1, partial, mixed), (0, mixed))
                self.assertEqual(model.preset(3, partial, mixed), (partial, 0))
                for idx in range(5):
                    pos, shade = model.preset(idx, partial, mixed)
                    self.assertEqual(model.mode(pos, shade, partial, mixed), idx)
        self.assertEqual(model.mode(0, 50, 74, 65), 5)
        self.assertEqual(model.mode(0, 63, 74, 65), 1)
        self.assertEqual(model.mode(73, 1, 74, 65), 3)

    def test_upgrade(self):
        self.assertEqual(model.preset(1, 61), (0, 50))
        self.assertEqual(model.preset(3, 61), (61, 0))
        self.assertEqual(model.MODES["zh"][:5], ("夜帘", "混合", "日帘", "半开", "全开"))
