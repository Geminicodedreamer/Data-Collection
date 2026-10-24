"""Regression for the configured ASTS training-population overlap found at build."""
from pathlib import Path
from server.asts_jar_diagnostics import build_manifest


def test_common_panel_is_metadata_ordered_and_excludes_both_model_populations():
    root = Path(__file__).resolve().parents[2]
    pilot = build_manifest(root / "results", profile="pilot")
    smoke = build_manifest(root / "results", profile="smoke")
    assert len(pilot["tasks"]) == 28 and len(smoke["tasks"]) == 7
    for dataset, panel in pilot["validation_panel"].items():
        assert not set(panel["ids"]) & set(panel["excluded_union_training_ids"])
        assert smoke["validation_panel"][dataset]["ids"] == panel["ids"][:1]
        if dataset == "seoul_bike":
            assert "seoul_bike_0004704" in panel["previous_v3_ids"]
            assert "seoul_bike_0004704" not in panel["ids"]
        else:
            assert panel["ids"] == panel["previous_v3_ids"]
