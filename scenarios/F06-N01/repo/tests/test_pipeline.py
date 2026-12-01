import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.pipeline import load_pipeline, worst_case_seconds  # noqa: E402


def test_stage_order():
    names = [s.name for s in load_pipeline()]
    assert names.index("load") < names.index("clean") < names.index("export")


def test_worst_case_counts_retries():
    stages = load_pipeline()
    assert worst_case_seconds(stages) >= sum(s.timeout for s in stages)
