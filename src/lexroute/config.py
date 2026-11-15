"""Load and validate YAML configs (Build specs: Configs and defaults; P3.8, P4.6, P5.5).

A condition config is `configs/base.yaml` deep-merged with one small condition
file (`configs/c3.yaml`). The merged result is validated against `Config`; any
key that is not in the spec stops the run with the key's dotted path.

The config's SHA-256 (for the registry row) is the hash of the merged config as
canonical JSON, so a change to base.yaml changes every condition's hash.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from lexroute.io import sha256_bytes
from lexroute.schemas import Condition

BASE_NAME = "base.yaml"


class ConfigError(ValueError):
    """A config file is missing, malformed, or has unknown or invalid keys."""


class _Section(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _off(v: Any) -> Any:
    # YAML 1.1 reads a bare `off` as False; the spec writes `off` for disabled switches.
    return "off" if v is False else v


class IndexCfg(_Section):
    bm25: str
    dense: str
    embedder: str


class RetrievalCfg(_Section):
    mode: Literal["hybrid", "dense_only", "off"]
    per_list_k: int = Field(ge=1)
    rrf_k: int = Field(ge=1)
    reranker: str  # "off" or a reranker model name
    bm25_k1: float = Field(ge=0)  # applied at query time (Build specs: BM25 index)
    bm25_b: float = Field(ge=0, le=1)

    norm_off = field_validator("mode", "reranker", mode="before")(_off)


class BudgetCfg(_Section):
    articles: int = Field(ge=0)
    passages: int = Field(ge=0)


class R2Cfg(_Section):
    hyde: bool


class R3Cfg(_Section):
    max_subqueries: int = Field(ge=1, le=3)
    link_hops: int = Field(ge=0, le=1)
    decisions_per_article: int = Field(ge=0)
    link_window: int = Field(ge=1)
    max_iterations: int = Field(ge=1, le=3)


class AbstainCfg(_Section):
    threshold: float | None = Field(default=None, ge=0, le=1)


def _on_off(v: Any) -> Any:
    # `thinking: off` / `on` in YAML (read as False / True, or as the strings).
    return {"on": True, "off": False}.get(v, v) if isinstance(v, str) else v


class RouterCfg(_Section):
    type: Literal["none", "fixed", "rules", "learned"]
    fixed_route: Literal["R1", "R2", "R3"] | None = None
    features: list[Literal["complexity", "language"]]
    # A template with {model}, e.g. routers/{model}/router_c7_v1: one router per generator.
    model_path: str | None = None
    tau: dict[str, float] | None = None  # generator key -> tau (P5.4)

    @field_validator("tau")
    @classmethod
    def _tau_range(cls, v: dict[str, float] | None) -> dict[str, float] | None:
        for key, t in (v or {}).items():
            if not 0 <= t <= 1:
                raise ValueError(f"router.tau for {key} must be between 0 and 1")
        return v

    @model_validator(mode="after")
    def _fixed_needs_route(self) -> RouterCfg:
        if self.type == "fixed" and self.fixed_route is None:
            raise ValueError("router.type 'fixed' needs router.fixed_route (R1, R2 or R3)")
        if self.type != "fixed" and self.fixed_route is not None:
            raise ValueError("router.fixed_route is only allowed when router.type is 'fixed'")
        return self


class GeneratorCfg(_Section):
    backend: Literal["vllm", "api", "stub"]
    model: str  # a key in configs/models.yaml; `run --model` sets each of the three
    revision: str | None = None  # weights hash or dated API version, pinned at P4.6
    thinking: bool  # off (frozen; Design, How the models are chosen)
    decoding: Literal["greedy", "model_card"]
    max_output_tokens: int = Field(ge=1)
    aux_thinking: bool  # rewrite, decompose and HyDE calls; frozen off

    norm_on_off = field_validator("thinking", "aux_thinking", mode="before")(_on_off)


class PromptsCfg(_Section):
    answer: str
    rewrite: str
    hyde: str
    decompose: str


class Config(_Section):
    condition: Condition | None = None
    corpus_version: str
    questions_version: str
    seed: int
    index: IndexCfg
    retrieval: RetrievalCfg
    budget: BudgetCfg
    r2: R2Cfg
    r3: R3Cfg
    abstain: AbstainCfg
    router: RouterCfg
    generator: GeneratorCfg
    prompts: PromptsCfg


class LoadedConfig(BaseModel):
    config: Config
    path: str
    sha256: str


# Loading --------------------------------------------------------------------


def read_yaml(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise ConfigError(f"config file not found: {p}")
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ConfigError(f"{p}: invalid YAML: {e}") from e
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{p}: top level must be a mapping, got {type(data).__name__}")
    return data


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Return base with override applied; nested mappings merge, everything else replaces."""
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def _format_errors(source: str, err: ValidationError) -> str:
    lines = [f"{source}: invalid config"]
    for e in err.errors():
        loc = ".".join(str(x) for x in e["loc"])
        if e["type"] == "extra_forbidden":
            lines.append(f"  unknown key '{loc}' (not in Build specs; check the spelling)")
        elif e["type"] == "missing":
            lines.append(f"  missing key '{loc}'")
        else:
            lines.append(f"  '{loc}': {e['msg']}" if loc else f"  {e['msg']}")
    return "\n".join(lines)


def config_sha256(merged: dict[str, Any]) -> str:
    canonical = json.dumps(merged, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256_bytes(canonical.encode("utf-8"))


OVERLAY_KEYS = frozenset({"corpus_version", "questions_version", "index"})


def load_config(
    path: str | Path,
    base_path: str | Path | None = None,
    overlay: str | Path | None = None,
    overrides: dict[str, Any] | None = None,
) -> LoadedConfig:
    """Load `path` merged over base.yaml (default: base.yaml next to `path`), then the
    `overlay` data file (`run --overlay configs/m0.yaml`) over both. An overlay may set only
    the data versions and index paths; it is part of the merged config, so of its hash.

    Loading base.yaml itself returns the defaults, with condition null.
    """
    p = Path(path)
    base_p = Path(base_path) if base_path else p.parent / BASE_NAME
    base = read_yaml(base_p)
    merged = base if p.resolve() == base_p.resolve() else deep_merge(base, read_yaml(p))
    if overlay is not None:
        extra = read_yaml(overlay)
        bad = sorted(set(extra) - OVERLAY_KEYS)
        if bad:
            raise ConfigError(
                f"{overlay}: an overlay may set only {', '.join(sorted(OVERLAY_KEYS))}; "
                f"not {', '.join(bad)} (a condition file sets the rest)"
            )
        merged = deep_merge(merged, extra)
    if overrides:  # `run --model` and `--backend`: part of the hash, so of the registry row
        merged = deep_merge(merged, overrides)
    try:
        cfg = Config.model_validate(merged)
    except ValidationError as e:
        raise ConfigError(_format_errors(str(p), e)) from None
    return LoadedConfig(config=cfg, path=str(path), sha256=config_sha256(merged))


def check_reranker(retrieval: RetrievalCfg) -> None:
    """Only `off` until P4.2 names a reranker model (Build specs: Route mechanics)."""
    if retrieval.reranker != "off":
        raise ConfigError(
            f"retrieval.reranker is '{retrieval.reranker}': only 'off' is accepted until P4.2 "
            "names a reranker model"
        )


def check_iterations(r3: R3Cfg) -> None:
    """Only one R3 round until a later step specifies a second (Build specs: Route mechanics)."""
    if r3.max_iterations != 1:
        raise ConfigError(
            f"r3.max_iterations is {r3.max_iterations}: only 1 is accepted until a later step "
            "specifies what a second round does (P4.2 decides whether to pilot it)"
        )


def check_abstain(abstain: AbstainCfg) -> None:
    """No threshold until P4.5 fixes the evidence score (Build specs: Context assembly and
    abstention, item 6). Today's score divides by the number of lists a route fuses, so its
    ceiling is 1.00 for R1, 0.67 for R2 and 0.29 for R3 with three sub-queries: one threshold
    would abstain by route, not by evidence."""
    if abstain.threshold is not None:
        raise ConfigError(
            f"abstain.threshold is {abstain.threshold}: only null (never abstain) is accepted "
            "until P4.5 chooses an evidence score that means the same in every route"
        )


def require_runnable(cfg: Config) -> Condition:
    """The checks `lexroute run` makes before it registers a run."""
    check_reranker(cfg.retrieval)
    check_iterations(cfg.r3)
    check_abstain(cfg.abstain)
    if cfg.condition is None:
        raise ConfigError("config has no condition; set `condition: C0` ... `C7`")
    if cfg.condition == "C8":
        raise ConfigError("C8 (oracle) has no run; it is derived by `lexroute oracle` at P7.8")
    if cfg.router.type == "learned" and cfg.router.model_path is None:
        raise ConfigError(f"{cfg.condition}: router.model_path is not set (set at P5.5)")
    return cfg.condition
