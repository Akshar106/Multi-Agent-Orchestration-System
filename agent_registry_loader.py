import json
import warnings
import numpy as np
from embeddings import embed_text

# Maps each role to what primary_user values grant access.
ROLE_ACCESS_MAP = {
    "student": {"students", "student employees"},
    "faculty": {"faculty", "students", "staff", "researchers",
                "administrators", "registrar staff", "hr administrators",
                "registrars", "supervisors", "authorized third parties", "visitors"},
    "staff":   {"staff", "students", "faculty", "researchers",
                "administrators", "registrar staff", "hr administrators",
                "registrars", "supervisors", "authorized third parties", "visitors"},
}

# Weights for separate embedding components
WEIGHT_DESCRIPTION = 0.60
WEIGHT_KEYWORDS    = 0.25
WEIGHT_NAME_CAT    = 0.15

REQUIRED_FIELDS = {"id", "name", "description"}

# Defaults applied silently for optional fields that are missing from the registry.
# A warning is emitted so problems surface at startup rather than at routing time.
OPTIONAL_FIELD_DEFAULTS: dict = {
    "category":       "Uncategorized",
    "url":            "#",
    "keywords":       [],
    "negative_scope": [],
    "primary_users":  [],
    "role_exclusive": False,
    "api_config":     None,
}


class ApplicationAgent:
    def __init__(self, config: dict):
        self.id             = config["id"]
        self.name           = config["name"]
        self.description    = config["description"]
        self.category       = config.get("category", "")
        self.url            = config.get("url", "#")
        self.keywords       = config.get("keywords", [])
        self.negative_scope = config.get("negative_scope", [])
        self.primary_users  = config.get("primary_users", [])
        self.role_exclusive = config.get("role_exclusive", False)
        self.api_config     = config.get("api_config", None)

        # Separate weighted embeddings for Tier 2 fallback routing
        emb_desc = embed_text(self.description)
        emb_kw   = embed_text(', '.join(self.keywords)) if self.keywords else emb_desc
        emb_name = embed_text(f"{self.name}. Category: {self.category}")

        combined = (
            WEIGHT_DESCRIPTION * emb_desc +
            WEIGHT_KEYWORDS    * emb_kw +
            WEIGHT_NAME_CAT    * emb_name
        )
        norm = np.linalg.norm(combined)
        self.embedding = combined / norm if norm > 0 else combined

    def is_accessible_by(self, user_role: str) -> bool:
        if not self.primary_users:
            return True
        if user_role is None:
            return True
        allowed_tags = ROLE_ACCESS_MAP.get(user_role.lower(), set())
        agent_tags   = {u.lower() for u in self.primary_users}
        return bool(allowed_tags & agent_tags)


def _apply_defaults_and_warn(app: dict, index: int) -> dict:
    """Fill missing optional fields with safe defaults; emit a warning per gap."""
    patched = dict(app)
    for field, default in OPTIONAL_FIELD_DEFAULTS.items():
        if field not in patched:
            warnings.warn(
                f"Agent at index {index} (id={app.get('id', '?')!r}) "
                f"is missing optional field '{field}'; defaulting to {default!r}.",
                stacklevel=3,
            )
            patched[field] = default
    return patched


def load_agents(path: str) -> list[ApplicationAgent]:
    try:
        with open(path, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise RuntimeError(f"Agent registry not found: {path}")
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Malformed agent registry JSON: {e}")

    if not isinstance(data, list):
        raise RuntimeError("Agent registry must be a JSON array at the top level.")

    agents = []
    for i, app in enumerate(data):
        if not isinstance(app, dict):
            raise ValueError(f"Agent at index {i} is not a JSON object.")
        missing = REQUIRED_FIELDS - set(app.keys())
        if missing:
            raise ValueError(
                f"Agent at index {i} (id={app.get('id', '?')!r}) "
                f"is missing required fields: {missing}"
            )
        app = _apply_defaults_and_warn(app, i)
        agents.append(ApplicationAgent(app))

    return agents
