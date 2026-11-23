"""A stub backend for tests: fixed, valid replies for every prompt name, no network.

Replies are clearly fake (rule 5). The answer stub cites the first source ID in
the prompt's SOURCES block, so run tests exercise the citation path; with no
sources it replies INSUFFICIENT.
"""

from __future__ import annotations

import hashlib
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
        # Prompt set v2's brief (a v1 reply's extra keys are ignored).
        "ask": "FAKE STUB ask: can the owner make me leave right away?",
        "key_facts": ["FAKE STUB fact: I rent a room", "FAKE STUB fact: the owner wants me out"],
    },
    "qgen_oos": {
        "situation": "FAKE STUB out-of-scope situation.",
        "legal_issue": "FAKE STUB out-of-scope issue.",
        "ask": "FAKE STUB ask: how do I get this done?",
        "key_facts": ["FAKE STUB fact: it expired", "FAKE STUB fact: I need it next month"],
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
_ANY_ID = re.compile(r"\[([A-Z][A-Z0-9]*-[0-9A-Za-z-]+)\]")
_RESTS_ON = re.compile(r"resting on ([A-Z][A-Z0-9]*-[0-9A-Za-z-]+)")
_BAND = re.compile(r"^CODE-SWITCHING LEVEL: (low|mid|high)$", re.MULTILINE)

# Stage B, Filipino, by target band (each lands in its band; FAKE-0 has a digit, so the
# code-switch counter skips it).
FIL_BY_BAND = {
    "low": "Pwede ba akong paalisin agad ng may-ari ng bahay na inuupahan ko? FAKE-0",
    "mid": "Pwede ba akong paalisin agad ng landlord kahit bayad na ang deposit ko? FAKE-0",
    "high": "Pwede ba akong i-evict ng landlord kahit fully paid na yung deposit ko? FAKE-0",
}


def _block(prompt: str, head: str, stop: str) -> str:
    start = prompt.find(head)
    if start < 0:
        return ""
    end = prompt.find(stop, start + len(head))
    return prompt[start + len(head) : end if end >= 0 else None]


def stub_stage_a(prompt: str) -> str | None:
    """Answer points that cite the prompt's own source IDs, so they pass Stage A's check."""
    ids = list(dict.fromkeys(_SOURCE_ID.findall(_block(prompt, "SOURCES:", "BANNED TERMS"))))
    if not ids:
        return None
    ids = (ids * 2)[: max(2, min(len(ids), 4))]
    reply = dict(FIXED_JSON["qgen_a"])
    # Each point names its source in words, so the stub check can tell what a point needs
    # when the prompt shows the points without their source IDs (check_v2).
    reply["answer_points"] = [
        {"point": f"FAKE STUB point {i} resting on {c}", "source": c} for i, c in enumerate(ids, 1)
    ]
    return json.dumps(reply, ensure_ascii=False)


def stub_check(prompt: str) -> str | None:
    """Supported only if every required point's source is among the prompt's sources."""
    given = set(_SOURCE_ID.findall(_block(prompt, "SOURCES:", "REQUIRED POINTS:")))
    points = _block(prompt, "REQUIRED POINTS:", "\n\nFor each")
    needed = _ANY_ID.findall(points) + _RESTS_ON.findall(points)
    if not needed:
        return None
    ok = all(n in given for n in needed)
    return json.dumps({"points": [{"point": "FAKE STUB", "supported": ok}], "all_supported": ok})


_POINT_LINE = re.compile(r"^\d+\. ", re.MULTILINE)


def stub_judge(prompt: str) -> str | None:
    """One verdict per rubric point: every point covered when the graded answer cites a
    source, missing when it doesn't (so an INSUFFICIENT answer is all missing)."""
    points = _block(prompt, "RUBRIC POINTS:\n", "\nANSWER TO GRADE:")
    n = len(_POINT_LINE.findall(points))
    if not n:
        return None
    answer = _block(prompt, "ANSWER TO GRADE:\n", "\n\nFor each rubric point")
    verdict = "covered" if _ANY_ID.search(answer) else "missing"
    return json.dumps({
        "points": [{"n": i, "verdict": verdict} for i in range(1, n + 1)],
        "legally_wrong": False, "reason": "FAKE STUB reason.",
    })  # fmt: skip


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
        if key == "qgen_a" and (reply := stub_stage_a(prompt)):
            return reply
        if key == "check" and (reply := stub_check(prompt)):
            return reply
        if key == "judge" and (reply := stub_judge(prompt)):
            return reply
        if key in ("qgen_b_en", "qgen_b_fil"):
            m = _BAND.search(prompt)
            base = FIL_BY_BAND[m.group(1)] if key == "qgen_b_fil" and m else None
            base = (base or FIXED_JSON[key]["question"]).removesuffix(" FAKE-0")
            # A number from the writer, the call count and the prompt, so no two questions
            # are the same text (the near-duplicate check would flag them all).
            k = self._seen.get(key, 0)
            self._seen[key] = k + 1
            n = int(hashlib.sha256(f"{self.model}:{k}:{prompt}".encode()).hexdigest(), 16)
            return json.dumps({"question": f"{base} FAKE-{n % 10**6}"}, ensure_ascii=False)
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
