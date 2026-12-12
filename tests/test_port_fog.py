"""Port fog (Roger): the ports of the sea you begin in are on your charts; the rest come on as you sight them."""
import json
import unittest

from pygame import Vector2

import save
from sailing import SIGHT, PortTraffic, Voyage, chart_for
from seas import BISCAY, NARROW_SEAS


class PortFog(unittest.TestCase):
    def setUp(self):
        self.voyage = Voyage(chart_for(NARROW_SEAS))

    def test_the_starting_sea_s_ports_are_known_and_no_others(self):
        for port in NARROW_SEAS.ports:
            self.assertTrue(self.voyage.on_charts(port.name), port.name)
        self.assertFalse(any(self.voyage.on_charts(port.name) for port in BISCAY.ports
                             if port.name not in NARROW_SEAS.port_names.values()))

    def test_a_port_comes_on_the_charts_when_sighted(self):
        port = self.voyage.chart.ports[0]
        self.voyage.charted.discard(port.name)
        self.voyage.position = Vector2(port.position) + Vector2(SIGHT + 2, 0)
        self.assertEqual(self.voyage.discover(), [])
        self.voyage.position = Vector2(port.position) + Vector2(SIGHT - 1, 0)
        self.assertEqual(self.voyage.discover(), [port.name])
        self.assertTrue(self.voyage.on_charts(port.name))
        self.assertIn("in sight", self.voyage.notice)

    def test_a_port_named_in_talk_is_only_heard_of(self):
        far = next(port.name for port in BISCAY.ports if not self.voyage.on_charts(port.name))
        self.voyage.tell("rumour", f"They say wine fetches well in {far} this week.")
        self.assertIn(far, self.voyage.heard)
        self.assertFalse(self.voyage.on_charts(far))

    def test_what_you_know_is_saved(self):
        far = next(port.name for port in BISCAY.ports if not self.voyage.on_charts(port.name))
        self.voyage.charted.add(far)
        self.voyage.heard.add("Lisbon")
        traffics = {NARROW_SEAS.key: PortTraffic(self.voyage.chart)}
        saved = save.restore(json.loads(json.dumps(save.snapshot(self.voyage, NARROW_SEAS, traffics))))
        self.assertIn(far, saved.voyage.charted)
        self.assertEqual(saved.voyage.heard, {"Lisbon"})

    def test_an_old_save_loses_nothing_it_knew(self):
        self.voyage.meet(BISCAY)  # a sea reached before the fog came in
        traffics = {NARROW_SEAS.key: PortTraffic(self.voyage.chart)}
        data = json.loads(json.dumps(save.snapshot(self.voyage, NARROW_SEAS, traffics)))
        del data["voyage"]["charted"], data["voyage"]["heard"]
        saved = save.restore(data)
        for port in BISCAY.ports:
            self.assertTrue(saved.voyage.on_charts(port.name), port.name)
