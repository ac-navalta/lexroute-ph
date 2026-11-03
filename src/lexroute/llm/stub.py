"""A stub backend for tests: fixed, valid replies for every prompt name, no network.

Replies are clearly fake (rule 5). The answer stub cites the first source ID in
the prompt's SOURCES block, so run tests exercise the citation path; with no
sources it replies INSUFFICIENT.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from lexroute.llm.base import LLMBackend, LLMResponse, prompt_key

DISCLAIMER_EN = "This is legal information, not legal advice."

FIXED_JSON: dict[str, dict] = {
    "qgen_a": {
        "situation": "FAKE STUB situation: a person rents a room and the owner wants them out.",
        "legal_issue": "FAKE STUB legal issue.",
        "answer_points": [
            {"point": "FAKE STUB point one", "source": "CC-9001"},
            {"point": "FAKE STUB point two", "source": "CC-9002"},
        ],
    },
    "qgen_oos": {
        "situation": "FAKE STUB out-of-scope situation.",
        "legal_issue": "FAKE STUB out-of-scope issue.",
        "answer_points": [
            {
                "point": "The question falls outside the civil-law sources; seek the right help.",
                "source": None,
            }
        ],
    },
    "qgen_b_en": {"question": "FAKE STUB: can my landlord make me leave right away?"},
    "qgen_b_fil": {"question": "FAKE STUB: pwede ba akong paalisin agad ng landlord ko?"},
    "check": {
        "points": [{"point": "FAKE STUB point one", "supported": True}],
        "all_supported": True,
    },
    "rewrite": {"query": "FAKE STUB eject the lessee notice"},
    "hyde": {"passage": "FAKE STUB passage in the style of an article."},
    "decompose": {"subqueries": ["FAKE STUB rule", "FAKE STUB exception"]},
    "judge": {
        "points": [{"n": 1, "verdict": "covered"}],
        "legally_wrong": False,
        "reason": "FAKE STUB reason.",
    },
    "support": {"supported": True},
}

_SOURCE_ID = re.compile(r"^\[([A-Z][A-Z0-9]*-[0-9A-Za-z-]+)\]", re.MULTILINE)


def _tokens(text: str) -> int:
    return len(text.split())


def stub_answer(prompt: str) -> str:
    sources = prompt.split("QUESTION:", 1)[0]
    m = _SOURCE_ID.search(sources)
    if m is None:
        return f"INSUFFICIENT: FAKE STUB answer; the sources do not cover this. {DISCLAIMER_EN}"
    return f"FAKE STUB answer based on the source [{m.group(1)}]. {DISCLAIMER_EN}"


@dataclass
class StubBackend(LLMBackend):
    model: str = "stub"
    # Per-prompt overrides: a fixed reply, or a list of replies used in order (then repeated).
    responses: dict[str, str | list[str]] = field(default_factory=dict)
    _seen: dict[str, int] = field(default_factory=dict, repr=False)

    def reply_for(self, prompt_name: str, prompt: str) -> str:
        key = prompt_key(prompt_name)
        if key in self.responses:
            r = self.responses[key]
            if isinstance(r, str):
                return r
            i = self._seen.get(key, 0)
            self._seen[key] = i + 1
            return r[min(i, len(r) - 1)]
        if key in ("answer", "answer_closed"):
            return stub_answer(prompt)
        return json.dumps(FIXED_JSON[key], ensure_ascii=False)

    def _generate(self, prompt_name: str, prompt: str) -> LLMResponse:
        text = self.reply_for(prompt_name, prompt)
        return LLMResponse(
            text=text,
            model=self.model,
            tokens_in=_tokens(prompt),
            tokens_out=_tokens(text),
            latency_ms=0,
        )
