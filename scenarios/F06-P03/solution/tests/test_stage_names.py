import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.pipeline import load_pipeline, stage_names  # noqa: E402


def test_stage_names_follow_the_order_of_the_file(tmp_path):
    config = tmp_path / "pipeline.json"
    stages = [{"name": n, "timeout": 10, "retries": 0} for n in ("b", "a", "c")]
    config.write_text(json.dumps({"stages": stages}), encoding="utf-8")
    assert stage_names(config) == ["b", "a", "c"]


def test_stage_names_of_the_default_config():
    assert stage_names() == [s.name for s in load_pipeline()]
