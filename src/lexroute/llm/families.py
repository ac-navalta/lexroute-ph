"""The role-family rule (Design: How the models are chosen; Build specs: configs/models.yaml).

Writing, answering and judging never share a model family. `check_job` reads the whole of
`configs/models.yaml` and refuses a job before any call is made if:

* a model the job uses is not in the file, or is used outside its `roles`; or
* any family appears in two roles anywhere in the file (so adding a model with a clashing
  family stops every job, not only the one that uses it).
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

Role = Literal["answering", "writing", "judging"]
ROLES: tuple[Role, ...] = ("answering", "writing", "judging")
MODELS_PATH = Path("configs/models.yaml")


class FamilyError(ValueError):
    """A job would break the role-family rule, or models.yaml is invalid."""


class ModelEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str
    family: str
    roles: list[Role] = Field(min_length=1)
    hf_id: str | None = None
    api: str | None = None
    api_model: str | None = None
    base_url: str | None = None
    key_env: str | None = None
    thinking: bool = False
    max_output_tokens: int = Field(default=8192, ge=1)
    request_extra: dict | None = None  # extra request fields from the provider's docs
    # The model card's sampling values (temperature, top_p, top_k, ...), copied by a person;
    # used only with generator.decoding: model_card (Build specs: Answer contract).
    sampling: dict | None = None
    # The chat-template switches the model card names (e.g. a reasoning level), copied by a
    # person; the vLLM backend passes them with `enable_thinking` (Build specs: Judge scoring
    # at M0). No answering model has any.
    template_kwargs: dict | None = None
    # Through a router such as OpenRouter: the provider that must serve every call. A reply
    # that names another provider stops the run (Build specs: configs/models.yaml).
    served_by: str | None = None
    licence: str | None = None
    revision: str | None = None
    family_read: str | None = None

    @field_validator("thinking", mode="before")
    @classmethod
    def _on_off(cls, v):
        return {"on": True, "off": False}.get(v, v) if isinstance(v, str) else v

    @property
    def hosted(self) -> bool:
        return self.api is not None


def load_models(path: str | Path = MODELS_PATH) -> dict[str, ModelEntry]:
    p = Path(path)
    if not p.is_file():
        raise FamilyError(f"{p} not found; every model the study calls must be listed there")
    try:
        raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise FamilyError(f"{p}: invalid YAML: {e}") from e
    if not isinstance(raw, dict):
        raise FamilyError(f"{p}: top level must be a mapping of model keys")
    models: dict[str, ModelEntry] = {}
    for key, body in raw.items():
        if not isinstance(body, dict):
            raise FamilyError(f"{p}: {key}: expected a mapping")
        try:
            models[str(key)] = ModelEntry.model_validate({"key": str(key), **body})
        except ValidationError as e:
            msgs = "; ".join(
                f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors(include_url=False)
            )
            raise FamilyError(f"{p}: {key}: {msgs}") from None
    return models


def family_clashes(models: dict[str, ModelEntry]) -> list[str]:
    """Every family used in more than one role, as readable lines (empty if none)."""
    roles_of: dict[str, dict[str, set[str]]] = {}
    for m in models.values():
        for role in m.roles:
            roles_of.setdefault(m.family.casefold(), {}).setdefault(role, set()).add(m.key)
    lines = []
    for fam_roles in roles_of.values():
        if len(fam_roles) > 1:
            fam = next(models[k].family for keys in fam_roles.values() for k in keys)
            parts = [f"{r}: {', '.join(sorted(keys))}" for r, keys in sorted(fam_roles.items())]
            lines.append(f"family {fam} is used for more than one role ({'; '.join(parts)})")
    return lines


def check_job(
    role: Role, keys: list[str], models: dict[str, ModelEntry] | None = None
) -> dict[str, ModelEntry]:
    """Refuse a job that breaks the role-family rule; return the entries it may use."""
    models = load_models() if models is None else models
    problems = family_clashes(models)
    for k in keys:
        if k not in models:
            problems.append(f"model '{k}' is not in configs/models.yaml")
        elif role not in models[k].roles:
            problems.append(
                f"model '{k}' may play {', '.join(models[k].roles)}, not {role} "
                "(Design: the role-family rule)"
            )
    if problems:
        raise FamilyError("refusing to start: " + "; ".join(problems))
    return {k: models[k] for k in keys}
