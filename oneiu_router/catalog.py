"""
App Catalog
===========
One YAML card per application in catalog/apps/<id>.yaml. The card is the single
source of truth for routing: what the app handles, what it is NOT for (and which
app to use instead), who may use it, IU shorthand, and example phrasings.

Adding an application = adding a card. No code changes, no thresholds to retune.
"""

import os
import glob
import hashlib
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

Role = Literal["student", "faculty", "staff"]
ROLES: tuple[str, ...] = ("student", "faculty", "staff")


class NotFor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task: str
    use:  str | None = None   # app id to use instead; None = no app handles it


class AppCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id:            str = Field(pattern=r"^[a-z0-9_]+$")
    name:          str
    url:           str
    category:      str
    owner:         str | None = None
    audience:      list[str] = []        # who it's for, in plain words (shown to the LLM)
    restricted_to: list[Role] = []       # hard rule: only these roles may be routed here
    summary:       str
    tasks:         list[str] = Field(min_length=1)
    not_for:       list[NotFor] = []
    aliases:       list[str] = []
    examples:      list[str] = []

    @field_validator("url")
    @classmethod
    def _url(cls, v: str) -> str:
        if not v.startswith(("https://", "http://")):
            raise ValueError("url must start with http:// or https://")
        return v

    def allows(self, role: str) -> bool:
        return not self.restricted_to or role in self.restricted_to


class CatalogError(ValueError):
    pass


class Catalog:
    def __init__(self, apps: list[AppCard], version: str):
        self.apps    = {a.id: a for a in apps}
        self.version = version

    def __len__(self) -> int:
        return len(self.apps)

    def __iter__(self):
        return iter(self.apps.values())

    def get(self, app_id: str) -> AppCard | None:
        return self.apps.get(app_id)


def load_catalog(directory: str) -> Catalog:
    """Loads and cross-validates every card. Raises CatalogError listing all problems."""
    paths = sorted(glob.glob(os.path.join(directory, "*.yaml")))
    if not paths:
        raise CatalogError(f"No app cards found in {directory}")

    apps, problems, digest = [], [], hashlib.sha256()
    for path in paths:
        with open(path, "rb") as f:
            raw = f.read()
        digest.update(raw)
        stem = os.path.splitext(os.path.basename(path))[0]
        try:
            card = AppCard.model_validate(yaml.safe_load(raw))
        except Exception as e:
            problems.append(f"{os.path.basename(path)}: {e}")
            continue
        if card.id != stem:
            problems.append(f"{os.path.basename(path)}: id {card.id!r} must match the file name")
        apps.append(card)

    ids = [a.id for a in apps]
    for dup in {i for i in ids if ids.count(i) > 1}:
        problems.append(f"duplicate app id {dup!r}")
    for app in apps:
        for nf in app.not_for:
            if nf.use is not None and nf.use not in ids:
                problems.append(f"{app.id}: not_for points at unknown app {nf.use!r}")

    if problems:
        raise CatalogError("Invalid catalog:\n  " + "\n  ".join(problems))
    return Catalog(apps, version=digest.hexdigest()[:12])
