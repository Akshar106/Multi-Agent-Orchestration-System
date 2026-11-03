import os

import pytest
import yaml

from oneiu_router.catalog import load_catalog, CatalogError
from oneiu_router.retrieval import tokenize, split_clauses


# --- catalog -----------------------------------------------------------------
def test_catalog_loads_every_app(catalog):
    assert len(catalog) == 33
    assert all(app.tasks for app in catalog)


def test_restricted_apps_follow_roles(catalog):
    sis = catalog.get("sis_administrative")
    assert not sis.allows("student")
    assert sis.allows("staff") and sis.allows("faculty")
    assert catalog.get("canvas").allows("student")


def test_invalid_card_is_rejected(tmp_path, catalog):
    card = catalog.get("canvas").model_dump()
    card["not_for"] = [{"task": "anything", "use": "no_such_app"}]
    with open(os.path.join(tmp_path, "canvas.yaml"), "w") as f:
        yaml.safe_dump(card, f)
    with pytest.raises(CatalogError, match="no_such_app"):
        load_catalog(str(tmp_path))


def test_card_id_must_match_file_name(tmp_path, catalog):
    with open(os.path.join(tmp_path, "renamed.yaml"), "w") as f:
        yaml.safe_dump(catalog.get("canvas").model_dump(), f)
    with pytest.raises(CatalogError, match="file name"):
        load_catalog(str(tmp_path))


# --- text helpers ------------------------------------------------------------
def test_tokenize_joins_shorthand():
    assert tokenize("Download my W-2 from BUY.IU, I'm done") == ["download", "my", "w2", "from", "buyiu", "im", "done"]


def test_split_clauses():
    assert split_clauses("pay my tuition and set up Duo, then print my essay") == \
        ["pay my tuition", "set up Duo", "print my essay"]
    assert split_clauses("check my email") == ["check my email"]


# --- retrieval ---------------------------------------------------------------
def test_role_filter_removes_restricted_apps(retriever):
    query = "update a student's enrollment record in the administrative SIS"
    student, _ = retriever.candidates(query, "student")
    staff, _   = retriever.candidates(query, "staff")
    assert "sis_administrative" not in {c.app_id for c in student}
    assert staff[0].app_id == "sis_administrative"


def test_alias_finds_short_app_names(retriever):
    assert retriever.retrieve("W2", "staff")[0].app_id == "w2_tax_form"
    assert retriever.retrieve("duo", "student")[0].app_id == "duo_push"


def test_best_match_is_not_diluted_by_averaging(retriever):
    # The old Tier 1 averaged the top-5 matches and sent this to Student Center.
    assert retriever.retrieve("print my homework", "student")[0].app_id == "iu_print_mobile"


def test_every_clause_contributes_candidates(retriever):
    cands, clauses = retriever.candidates(
        "find a roommate, apply for housing, get a meal plan, and learn the bus routes to campus", "student")
    assert len(clauses) == 4
    assert {"buy_sell_trade", "housing", "iu_dining_meal_plans", "bus_schedule"} <= {c.app_id for c in cands}


def test_gibberish_has_no_known_words(retriever):
    assert not retriever.has_known_words("xkzqpwtmv bwihjbw")
    assert retriever.has_known_words("apply for dorms nxt yr")
