"""The picture tells the sentence: right substances, right labels, the thing of the title on screen."""
import collections
import unittest

from shortsbot import choose, motion, pixel, visuals
from shortsbot.scenes_chem import MOLECULES

FORMULAS = {"ammonia": {"N": 1, "H": 3}, "peroxide": {"H": 2, "O": 2}, "ozone": {"O": 3},
            "ethanol": {"C": 2, "H": 6, "O": 1}, "acetic": {"C": 2, "H": 4, "O": 2},
            "carbonic": {"H": 2, "C": 1, "O": 3}, "citric": {"C": 6, "H": 8, "O": 7}}
SENTENCES = {"ammonia": "Ammonia has a sharp smell.", "peroxide": "Hydrogen peroxide foams on a cut.",
             "ozone": "Ozone blocks ultraviolet light.", "ethanol": "Alcohol moves through your body.",
             "acetic": "Vinegar is sour.", "carbonic": "Carbonic acid falls apart.",
             "citric": "Citric acid makes it sour.", "protein": "An enzyme does the work."}
SAMPLES = (
    ("What happens if you swallow a coin", "coin",
     ["A small one slips down your throat.", "Your stomach starts to squeeze.", "Enzymes attack food around it.",
      "Stomach acid is very strong.", "Most leave in a few days."]),
    ("Lemon and baking soda", "lemon",
     ["Sour juice meets a white powder.", "Citric acid gives away its protons.", "Carbonic acid falls apart.",
      "Carbon dioxide bubbles rush out.", "That is the fizz you see."]),
    ("The 1893 food wall called the Automat", "",
     ["In 1893 a restaurant had no waiters.", "Food waited behind a small glass door.",
      "You dropped a coin into the slot.", "The door opened and you took your meal.", "Sales grew by 50 percent."]),
)


class MatchTest(unittest.TestCase):
    def test_new_molecules_have_the_right_atoms_and_bonds(self):
        for name, formula in FORMULAS.items():
            atoms, bonds = MOLECULES[name]
            self.assertEqual(collections.Counter(a for a, _, _ in atoms), formula, name)
            if name == "ozone":  # its two bonds are shared, the usual valences do not apply
                continue
            used = collections.Counter()
            for i, j, order in bonds:
                used[i] += order
                used[j] += order
            for i, (element, _, _) in enumerate(atoms):
                self.assertEqual(used[i], {"H": 1, "O": 2, "N": 3, "C": 4}[element], (name, i))

    def test_a_named_substance_gets_its_own_drawing(self):
        for name, sentence in SENTENCES.items():
            self.assertIn(name, choose.PROMPT)
            for theme in ("life", "chem"):
                got = choose.scenes_for([sentence], [], "", theme)[0]
                self.assertEqual((got["view"], got["device"]), ("molecule", name), (theme, sentence))

    def test_the_sample_videos(self):
        wrong = [{"view": "molecule", "device": "water", "label": "CITRIC ACID", "object": "chart"}]
        for topic, thing, sentences in SAMPLES:
            drawn = pixel.scenes_for(sentences, wrong, topic)
            paper = motion.clean_scenes(sentences, wrong, topic)
            self.assertEqual((len(drawn), len(paper)), (5, 5))
            self.assertNotIn(("water", "CITRIC ACID"), [(s["device"], s["label"]) for s in drawn], topic)
            self.assertNotIn("chart", [s["object"] for s in paper[:4]], topic)
            if thing:
                self.assertIn(thing, [s["device"] for s in drawn[:2]], topic)
                self.assertIn(thing, [s["object"] for s in paper[:2]], topic)

    def test_a_style_that_does_not_know_the_things_is_not_used(self):
        topic, _, sentences = SAMPLES[2]
        scenes = [{"view": v, "object": o, "object2": o} for v, o in (
            ("timeline", "vending"), ("scroll", "burger"), ("tool", "coin"), ("timeline", "door"), ("number", "chart"))]
        plan = {"topic": topic, "title": topic, "script": " ".join(sentences), "scenes": scenes, "visual_style": "pixel"}
        ch = {"niche": "history"}
        self.assertLess(visuals.fit(ch, plan, "pixel"), visuals.MIN_FIT)
        self.assertIn(visuals.settle(ch, dict(plan)), ("vector", "paper"))
        vague = dict(plan, topic="Patience", title="Patience", scenes=[],
                     script="It takes a while. Nobody knew that. They were so sure. Then it changed. That was it.")
        self.assertEqual(visuals.settle(ch, dict(vague)), "stock")
        self.assertEqual(visuals.settle(dict(ch, visual_style="pixel"), dict(vague)), "pixel")

    def test_a_word_with_another_meaning_draws_nothing_wrong(self):
        for sentence, wrong in (("The latest phone trend", "train"), ("How to train your brain", "train"),
                                ("Para que sirve el modo avion", "coin"), ("Your phone runs hot", "runner"),
                                ("Why the World Cup matters", "cup"), ("What eats your battery", "burger")):
            self.assertNotEqual(motion.object_for(sentence, ""), wrong, sentence)
            first = motion.clean_scenes([sentence, "Nobody knew that."], [], sentence)[:2]
            self.assertNotIn(wrong, [s["object"] for s in first], sentence)
        self.assertNotIn("skull", [s["object"] for s in motion.clean_scenes(
            ["They cut a small hole.", "It saved space."], [{"object": "phone"}], "The death of the headphone jack")])

    def test_the_topic_alone_does_not_prove_a_match(self):
        script = "It gets slower over time. Nobody told you. It just happens. They know it. That is it."
        plan = {"topic": "Your phone", "title": "Your phone", "script": script, "scenes": []}
        self.assertLess(visuals.fit({"niche": "tech"}, plan, "vector"), visuals.MIN_FIT)

    def test_a_list_from_the_ai_does_not_crash(self):
        plan = {"topic": "Lemon", "script": "Lemons are sour. They fizz.", "visual_style": "vector",
                "scenes": [{"object": ["lemon"], "object2": {}, "view": ["hero"], "event": None}]}
        for look in ("vector", "paper", "pixel"):
            self.assertIn(visuals.settle({}, dict(plan, visual_style=look)), ("vector", "paper", "pixel", "stock"))


if __name__ == "__main__":
    unittest.main()
