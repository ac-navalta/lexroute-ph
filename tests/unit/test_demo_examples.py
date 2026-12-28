"""The demo page's example cards take the routes RS-14's table and the page promise."""

import json
import re
from importlib import resources

from lexroute.features import query_features
from lexroute.router import rule_route

EXPECTED = {
    "Eviction, in English": ("R1", 9, 1),
    "Eviction, in Tagalog": ("R2", 15, 1),
    "Late rent, in Taglish": ("R1", 18, 1),
    "Loan interest, in English": ("R3", 26, 2),
    "Loan interest, in Tagalog": ("R3", 27, 2),
    "Outside the law covered": ("R1", 8, 0),
}


def test_each_example_card_takes_its_route():
    page = resources.files("lexroute").joinpath("demo_page.html").read_text(encoding="utf-8")
    block = re.search(r"const EXAMPLES = \[\n(.*?)\n\];", page, re.DOTALL).group(1)
    cards = json.loads("[" + block.rstrip().rstrip(",") + "]")
    got = {}
    for label, text in cards:
        f = query_features(text)
        got[label] = (rule_route(f).code, f.n_tokens, f.n_connectives)
    assert got == EXPECTED
