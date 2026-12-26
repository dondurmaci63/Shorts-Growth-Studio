"""The animation looks: every scene draws, the same topic repeats itself, different videos differ."""

import unittest
import zlib

from PIL import Image, ImageChops, ImageStat

from shortsbot import choose, motion, pixel, visuals

TOPICS = (
    ("technology", "Why your phone battery drains", "Your battery drains fast. The screen uses most power."),
    ("biology", "What blood does after a cut", "You cut your finger. Platelets form a clot in the blood vessel."),
    ("chemistry", "Why iron rusts", "A shiny iron nail turns brown. Oxygen atoms touch the metal."),
    ("history", "The fall of Constantinople", "In 1453 the city stood. Cannons hit the walls."),
)

TECH = (
    ("Why your phone battery drains", "Your battery drains fast. The screen uses most power. Apps keep the processor awake. The signal search costs energy. Lower the brightness to save it."),
    ("Why your wifi is slow", "Your wifi feels slow. The router sends radio waves. Walls block the signal. Neighbours crowd the network. Move the router higher."),
    ("What RAM really does", "Your phone has RAM. Apps stay open in memory. The processor reads it fast. A full memory closes apps. More is not always faster."),
    ("Virtual RAM explained", "Virtual RAM sounds magic. The phone borrows storage as memory. Storage is slower than RAM. The processor has to wait. It helps only a little."),
    ("The hidden Android diagnostic menu", "Your Android hides a menu. Type a code on the screen. It tests the battery. It checks the sensors and signal. Do not change settings there."),
    ("How 5G works", "5G uses higher frequencies. Towers send the signal. Walls block it easily. Your phone connects to the network. Speed rises near the tower."),
    ("How your phone camera sees", "Light enters the camera lens. A sensor catches the light. The processor cleans the picture. Memory stores the photo. The screen shows it."),
    ("How a touchscreen works", "You touch the screen. A grid senses your finger. The processor finds the spot. The app reacts at once. Water can confuse the screen."),
    ("What encryption does", "Your message is encrypted. A key locks the data. Hackers see only noise. It travels over the network. Only your friend can unlock it."),
    ("Why an SSD is fast", "An SSD has no moving parts. It stores data in memory cells. The processor asks for a file. It arrives very fast. A full drive slows down."),
    ("How GPS finds you", "Satellites send a signal. Your phone listens to them. The processor measures the delay. The network helps it start. Buildings block the signal."),
    ("How noise cancelling works", "Noise cancelling headphones listen outside. A chip reads the sound wave. It plays the opposite wave. The noise disappears. The battery powers it."),
)


def _run(topic, script, channel, recent=None, look="pixel"):
    sents = pixel.split_sentences(script)
    theme = pixel.theme_of(f"{topic} {script}", channel)
    design = pixel.design(theme, zlib.crc32(topic.encode()) % 1000, recent)
    starts, dur = [i * 1.5 for i in range(len(sents))], len(sents) * 1.5
    if look == "pixel":
        scenes = pixel.scenes_for(sents, [], topic, theme)
        return design, list(pixel.frames(scenes, starts, dur, 7, True, design))
    scenes = motion.clean_scenes(sents, [], topic)
    return design, list(motion.frames(look, scenes, starts, dur, 7, None, True, design))


def _picture(raw, size=(270, 480)):
    return Image.frombytes("RGB", size, raw)


def _difference(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


class LooksTest(unittest.TestCase):
    def test_every_scene_kind_draws(self):
        self.assertEqual(set(pixel.KINDS), set(pixel.VIEWS))
        n = 0
        for view in pixel.VIEWS:
            for subject in choose.SUBJECTS.get(view, ("phone",)):
                for event in pixel.EVENTS:
                    spec = {"view": view, "device": subject, "event": event, "label": "PART", "label2": "OTHER",
                            "time": "1453", "value": "20|80"}
                    look = pixel.design(("tech", "life", "chem", "history")[n % 4], n)
                    for kind in pixel.variants(view):
                        scene = kind(spec, 3.0, n, look)
                        pixel._overlay(pixel._art(scene, 1.4, spec, look, pixel._frame_of(look)), scene, 1.4)
                    n += 1

    def test_the_same_view_twice_or_more_draws(self):
        """A second number or comparison used to stop the drawing (2.1.0 to 2.2.3)."""
        for view in pixel.VIEWS:
            spec = {"view": view, "device": choose.SUBJECTS.get(view, ("phone",))[0], "event": "idle", "label": "PART",
                    "label2": "", "time": "", "value": "3|5"}
            for theme in ("tech", "life"):
                list(pixel.frames([dict(spec) for _ in range(4)], [0, .3, .6, .9], 1.2, 1, True, pixel.design(theme, 3)))

    def test_growing_things_start_from_nothing(self):
        for view in motion.VIEWS:
            scenes = motion.clean_scenes(["One thing."], [{"view": view, "event": "grow", "object": "cell", "label": "",
                                                           "label2": "", "value": "60 mph"}], "cells")
            for look in motion.LOOKS:
                list(motion.frames(look, scenes, [0], 1.0, 1, None, True, pixel.design("life", 3)))

    def test_every_object_draws(self):
        painter = motion.Painter("paper")
        for name in motion.OBJECTS:
            painter.on(Image.new("RGB", (motion.W, motion.H))).item(name, 360, 500, 300, .4)

    def test_channel_themes(self):
        for channel, topic, script in TOPICS:
            want = {"technology": "tech", "biology": "life", "chemistry": "chem", "history": "history"}[channel]
            self.assertEqual(pixel.theme_of(f"{topic} {script}", {"name": channel}), want)
            self.assertEqual(pixel.theme_of(f"{topic} {script}"), want)

    def test_scenes_follow_the_sentence(self):
        got = pixel.scenes_for(["Platelets form a clot.", "Red blood cells pass."], [], "cut finger", "life")
        self.assertEqual([(s["view"], s["device"]) for s in got], [("blood", "clot"), ("blood", "flow")])

    def test_an_unknown_object_is_not_replaced_by_the_first_one(self):
        ai = [{"view": "molecule", "device": "enzyme_blob"}, {"view": "atom", "device": "XX"}, {"view": "organ", "device": "gut"}]
        got = pixel.scenes_for(["Your stomach squeezes.", "It waits.", "Then it leaves."], ai, "a small thing", "life")
        self.assertEqual((got[0]["view"], got[0]["device"]), ("organ", "stomach"))
        self.assertNotIn(("molecule", "water"), [(s["view"], s["device"]) for s in got])
        self.assertNotIn("atom", [s["view"] for s in got])

    def test_a_label_names_what_is_drawn(self):
        ai = [{"view": "molecule", "device": "water", "label": x} for x in ("CITRIC ACID", "ENZYMES", "MUSCLES", "OXYGEN")]
        got = pixel.scenes_for(["One.", "Two.", "Three.", "Four."], ai, "x", "chem")
        self.assertEqual([(s["device"], s["label"]) for s in got],
                         [("citric", "CITRIC ACID"), ("protein", "ENZYMES"), ("water", ""), ("water", "OXYGEN")])

    def test_the_thing_of_the_title_is_seen_early(self):
        sents = ["A small one slips down.", "Your stomach squeezes."]
        topic = "What if you swallow a coin"
        got = pixel.scenes_for(sents, [{"view": "organ", "device": "stomach"}], topic, "life")
        self.assertIn(("tool", "coin"), [(s["view"], s["device"]) for s in got[:2]])
        got = motion.clean_scenes(sents, [{"view": "hero", "object": "stomach", "object2": "stomach"}], topic)
        self.assertIn("coin", [s["object"] for s in got[:2]])

    def test_a_chart_needs_a_trend(self):
        ai = [{"view": "chart", "object": "chart", "object2": "chart"}]
        flat = motion.clean_scenes(["The door opened."], ai, "x")[0]
        self.assertEqual((flat["view"], flat["object"] == "chart"), ("hero", False))
        self.assertEqual(motion.clean_scenes(["Sales grew by 50 percent."], ai, "x")[0]["view"], "chart")

    def test_label_lines_end_on_the_object(self):
        for name in motion.OBJECTS:
            x, y = motion.on_object(name, 360, 560, 450, (450, 506))
            shapes = [s[1] for s in motion._shapes(name, 0)]
            self.assertTrue(any(motion._covers(p, (x - 360) / 2.25, (y - 560) / 2.25) for p in shapes), name)

    def test_drawings_that_miss_the_sentences_give_way_to_footage(self):
        script = "Nobody expected it. Silence followed. Then everything changed. All of it vanished."
        plan = {"topic": "a strange tale", "script": script, "visual_style": "paper"}
        self.assertLess(visuals.fit({}, plan), .5)
        self.assertEqual(visuals.settle({}, dict(plan)), "stock")
        self.assertEqual(visuals.settle({"visual_style": "paper"}, dict(plan)), "paper")
        good = dict(plan, scenes=[{"view": "hero", "object": "house", "object2": "house"}])
        self.assertEqual(visuals.settle({}, good), "paper")

    def test_same_topic_same_video_and_loop(self):
        for look, size in (("pixel", (270, 480)), ("vector", (720, 1280))):
            _, topic, script = TOPICS[1]
            a, b = _run(topic, script, None, look=look)[1], _run(topic, script, None, look=look)[1]
            self.assertEqual(a, b)
            self.assertLess(_difference(_picture(a[0], size), _picture(a[-1], size)), 2)

    def test_recent_looks_are_avoided(self):
        recent = []
        for _ in range(8):
            look = pixel.design("chem", 5, recent)
            self.assertNotIn(pixel.signature(look), recent)
            recent.append(pixel.signature(look))
        looks = [s.split("|") for s in recent]
        self.assertEqual(len({x[1] for x in looks}), 8)  # palettes
        self.assertTrue(all(a[2] != b[2] and a[4] != b[4] for a, b in zip(looks, looks[1:])))
        pixel.design("tech", 1, ["pixel", "", None])  # older entries of the list are ignored

    def test_topics_look_different(self):
        pictures = []
        for channel, topic, script in TOPICS:
            raw = _run(topic, script, channel)[1]
            pictures.append(_picture(raw[len(raw) // 3]).resize((18, 32), Image.BOX))
        for i, a in enumerate(pictures):
            for b in pictures[i + 1:]:
                self.assertGreater(_difference(a, b), 20)

    def test_long_sentence_gets_another_shot(self):
        scenes = pixel.scenes_for(["The walls stood.", "Cannons fired."], [], "siege", "history")
        paced, _ = visuals._pace(scenes, [0, 7], 9)
        shown = pixel.compositions(paced, pixel.design("history", 1))
        self.assertEqual([x[0] for x in shown][:2], ["castle", "castle"])
        self.assertEqual([x[2] for x in shown][:2], [0, 1])  # the second shot is framed closer

    def test_twelve_tech_topics_do_not_repeat_each_other(self):
        recent, last = [], set()
        for topic, script in TECH:
            sents = pixel.split_sentences(script)
            theme = pixel.theme_of(f"{topic} {script}", {"name": "technology"})
            look = pixel.design(theme, zlib.crc32(topic.encode()) % 1000, recent)
            scenes = pixel.scenes_for(sents, [], topic, theme)
            shown = pixel.compositions(scenes, look)
            now = {x[:2] for x in shown}
            self.assertLessEqual(len(now & last), 1, f"{topic}: {sorted(now & last)}")
            for view, variant, repeat in shown:
                if repeat and len(pixel.variants(view)) > 1:
                    self.assertGreater(len({x[1] for x in shown if x[0] == view}), 1)
            recent, last = (recent + [pixel.signature(look, scenes)])[-8:], now

if __name__ == "__main__":
    unittest.main()
