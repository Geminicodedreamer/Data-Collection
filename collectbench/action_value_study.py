"""Frozen research questions and staged panels for development action replay."""
from __future__ import annotations

import copy

from .utils import digest


STUDY_SCHEMA = "jar-action-value-study-v1"
DATASETS = ["room_occupancy", "occupancy_detection", "movement_rss", "metro_traffic",
            "tetouan_power", "seoul_bike", "har"]
_SELECTORS = ["random", "asts", "jar_full"]
PROFILE_DEFAULTS = {
    "smoke": dict(datasets=["movement_rss"], limit=1, seeds=[0], diagnostic=dict(
        state_fractions=[0., .2], state_selectors=_SELECTORS, random_batches=4, max_single_units=16)),
    "pilot": dict(datasets=DATASETS, limit=2, seeds=[0, 1], diagnostic=dict(
        state_fractions=[0., .2, .3], state_selectors=_SELECTORS, random_batches=4, max_single_units=16)),
    "expanded": dict(datasets=DATASETS, limit=8, seeds=[0, 1, 2], diagnostic=dict(
        state_fractions=[0., .1, .2, .3], state_selectors=_SELECTORS, random_batches=4, max_single_units=32)),
}

QUESTIONS = [
    dict(id="H1", question="Do predicted risk and purchase gains track realized reconstruction improvement?",
         metrics=["risk_bias_mean", "risk_mae_mean", "risk_underestimate_fraction",
                  "predicted_one_step_gain_rank_correlation", "false_optimism_fraction",
                  "effect_sign_agreement", "effect_mae", "effect_rho_rank_correlation"],
         interpretation="Report signs, magnitudes, valid denominators and source-level consistency; "
                        "misalignment motivates value calibration, not a causal claim by itself."),
    dict(id="H2", question="Does the shortlist exclude useful batches, or does search mis-rank retained batches?",
         metrics=["shortlist_best_hit", "screening_regret", "scoring_regret", "total_regret"],
         interpretation="Compare the two regret components within the declared finite evaluated pool. "
                        "The pool optimum is not a global oracle; redundancy is not established by this comparison."),
    dict(id="H3", question="Does full search choose a better root batch than one-step scoring under the SAME "
                           "real shrinking-horizon rollout and purchase cost?",
         metrics=["full_minus_myopic_horizon_rho", "full_minus_myopic_horizon_nmae",
                  "full_vs_myopic_choice_diff", "full_myopic_horizon_outcome",
                  "comparison_horizon_steps", "multi_step_comparison_eligible"],
         interpretation="Compare paired root choices, continuation protocol and realized costs; retain ties "
                        "and missing pairs. Exclude horizon-one states from multi-step conclusions. "
                        "This tests local decision ranking, not global online planning benefit."),
]


def resolve_profile(profile="pilot", *, datasets=None, seeds=None, limit=None,
                    diagnostic_overrides=None, threshold_protocol=None):
    """Apply only explicitly supplied overrides, labeling any override as custom."""
    if profile not in PROFILE_DEFAULTS:
        raise ValueError("Unknown action-diagnostic profile: " + str(profile))
    resolved = copy.deepcopy(PROFILE_DEFAULTS[profile])
    overrides = []
    for name, value in (("datasets", datasets), ("seeds", seeds), ("limit", limit)):
        if value is not None:
            resolved[name] = copy.deepcopy(value)
            overrides.append(name)
    for name, value in (diagnostic_overrides or {}).items():
        if name not in resolved["diagnostic"]:
            raise ValueError("Unknown diagnostic override: " + name)
        if value is not None:
            resolved["diagnostic"][name] = copy.deepcopy(value)
            overrides.append("diagnostic." + name)
    if threshold_protocol is not None:
        overrides.append("threshold_protocol")
    resolved.update(requested_profile=profile, registered_profile="custom" if overrides else profile,
                    explicit_overrides=sorted(overrides))
    return resolved


def build_study(*, requested_profile, explicit_overrides, diagnostic, validation_panel,
                selection_seeds, limit_per_dataset, tasks, thresholds_changed):
    """Seal purpose and actual panel with settings; paths are excluded from study identity."""
    if requested_profile not in PROFILE_DEFAULTS:
        raise ValueError("Unknown requested study profile")
    registered = "custom" if explicit_overrides else requested_profile
    panel = {name: dict(split=value["split"], ids=list(value["ids"]))
             for name, value in validation_panel.items()}
    budget = {task["dataset"]: float(task["config"]["budget_fraction"]) for task in tasks}
    return dict(schema=STUDY_SCHEMA, phase=requested_profile, requested_profile=requested_profile,
        registered_profile=registered, explicit_overrides=sorted(explicit_overrides),
        purpose="Locate acquisition decision failures before redesign: value calibration, batch screening, "
                "or search ranking. This run does not claim an improved algorithm or paper novelty.",
        questions=copy.deepcopy(QUESTIONS), diagnostic=copy.deepcopy(diagnostic),
        validation_panel=panel, selection_seeds=list(selection_seeds), limit_per_dataset=limit_per_dataset,
        expected_task_count=len(tasks), budget_fractions=budget, thresholds_changed=bool(thresholds_changed),
        checkpoint_training_master_seed=0, test_records_evaluated=0,
        analysis=dict(aggregation="Average selection repetitions within source record before dataset summaries; "
                                   "deduplicate repeated checkpoints within each task and state selector. "
                                   "Keep selectors in separate strata; identical states across selectors and "
                                   "nested states are not independent observations.",
                      denominators="Publish valid, tied, missing and failed counts for each metric and question.",
                      decision_rule="Inspect direction, magnitude and consistency across sources. No arbitrary "
                                    "pass threshold or automatic architecture, threshold or search change.",
                      allowable_conclusions=["value_misalignment", "screening_loss", "scoring_loss",
                                             "mixed", "insufficient_evidence"],
                      integrity_failures=["test_or_training_overlap", "changed_data_or_checkpoint_identity",
                                          "unequal_paired_cost", "changed_plan_after_truth_access",
                                          "missing_or_changed_evidence", "unreported_failed_states"]),
        limits=["The evaluated action pool is finite and is not a global optimum.",
                "All selection seeds reuse one frozen training checkpoint; they are not training replications.",
                "Validation sources and nested states may share independent objects.",
                "This fixed-budget diagnostic does not establish equal-quality collection cost savings.",
                "H3 concerns paired local root choices, not full-versus-myopic deployment trajectories.",
                "States with only one affordable horizon step do not test multi-step search.",
                "Two pilot sources per dataset support mechanism triage, not broad statistical conclusions.",
                "A source held out from model fitting may have helped freeze thresholds; it is development data."],
        next_step="Return smoke and pilot evidence for review. Do not automatically launch expanded, retrain, "
                  "relax thresholds, select test records, or alter JAR. Expanded is an explicit later choice.")


def validate_study(manifest):
    """Reject stale study declarations or a named profile whose actual scope differs."""
    study = manifest.get("study")
    if not isinstance(study, dict) or study.get("schema") != STUDY_SCHEMA:
        raise ValueError("A frozen action-diagnostic research study is required")
    if manifest.get("study_hash") != digest(study):
        raise ValueError("Study hash mismatch")
    seeds = manifest["selection_seeds"]
    if not seeds or len(set(seeds)) != len(seeds) or any(type(seed) is not int or seed < 0 for seed in seeds):
        raise ValueError("Use unique nonnegative selection seeds")
    expected_keys = set()
    for dataset, panel in manifest["validation_panel"].items():
        if (panel.get("split") not in ("val", "train_nested") or not panel.get("ids")
                or len(set(panel["ids"])) != len(panel["ids"])):
            raise ValueError("Study panel requires unique held-out development records")
        expected_keys.update((dataset, sample_id, seed) for sample_id in panel["ids"] for seed in seeds)
    actual_keys = [(task["dataset"], task["sample_id"], task["master_seed"]) for task in manifest["tasks"]]
    if (not actual_keys or len(actual_keys) != len(set(actual_keys)) or set(actual_keys) != expected_keys
            or manifest.get("expected_task_count") != len(actual_keys)):
        raise ValueError("Study tasks must equal the complete panel-by-seed cross product")
    expected = build_study(requested_profile=study["requested_profile"],
        explicit_overrides=study["explicit_overrides"], diagnostic=manifest["diagnostic"],
        validation_panel=manifest["validation_panel"], selection_seeds=manifest["selection_seeds"],
        limit_per_dataset=manifest["limit_per_dataset"], tasks=manifest["tasks"],
        thresholds_changed=manifest["thresholds_changed"])
    if expected != study:
        raise ValueError("Frozen research study differs from actual manifest settings or purpose")
    if study["registered_profile"] != "custom":
        defaults = PROFILE_DEFAULTS[study["registered_profile"]]
        if (manifest["diagnostic"] != defaults["diagnostic"]
                or manifest["selection_seeds"] != defaults["seeds"]
                or manifest["limit_per_dataset"] != defaults["limit"]
                or set(manifest["validation_panel"]) != set(defaults["datasets"])
                or manifest["threshold_revision"] is not None
                or any(abs(value - .4) > 1e-12 for value in study["budget_fractions"].values())):
            raise ValueError("Named study profile differs from its registered scope; label overrides custom")
        if study["registered_profile"] in ("smoke", "pilot") and any(
                len(panel["ids"]) != defaults["limit"] for panel in manifest["validation_panel"].values()):
            raise ValueError("Named study profile cannot silently use fewer held-out source records")
    for task in manifest["tasks"]:
        panel = manifest["validation_panel"][task["dataset"]]
        provenance = task["provenance"]
        development = provenance["development_source"]
        if (task.get("split") != panel["split"] or task["config"].get("split") != panel["split"]
                or development.get("split") != panel["split"]):
            raise ValueError("Study tasks forbid test or inconsistent development splits")
        if task["sample_id"] not in development.get("ids", []):
            raise ValueError("Task is outside the frozen development source")
        if any(task["sample_id"] in ids for ids in provenance["checkpoint_training_records"].values()):
            raise ValueError("Task overlaps a frozen checkpoint's training population")
        if task.get("diagnostic") != manifest["diagnostic"]:
            raise ValueError("Per-task diagnostic settings differ from registered settings")
        if (task["config"].get("mode") != "fixed_budget"
                or float(task["config"]["budget_fraction"]) != study["budget_fractions"][task["dataset"]]):
            raise ValueError("Task budget differs from the fixed-budget registered study")
        if (provenance["checkpoint_training_master_seed"] != 0 or provenance["selection_seed"] != task["master_seed"]
                or provenance["seed_interpretation"] != "selection repetitions with the SAME trained checkpoint; not retraining seeds"):
            raise ValueError("Study must preserve frozen checkpoint and selection-seed interpretation")
        if (task["config"].get("action_value_study_hash") != manifest["study_hash"]
                or task["provenance"].get("action_value_study_hash") != manifest["study_hash"]):
            raise ValueError("Task is not bound to the frozen study")


# Runner-facing name keeps validation explicit at execution boundaries.
validate_study_manifest = validate_study
