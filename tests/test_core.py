import copy
from pathlib import Path

import pytest
import yaml

from ai_studio import captions, planner
from ai_studio.character import Character, CharacterError
from ai_studio.queue import Queue, WorkflowError

ELENA = Path(__file__).parent.parent / "characters" / "elena.yaml"


@pytest.fixture
def char():
    return Character.load(ELENA)


def _with(tmp_path, **changes):
    data = yaml.safe_load(ELENA.read_text(encoding="utf-8"))
    data.update(changes)
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(data), encoding="utf-8")
    return p


def test_rejects_minor(tmp_path):
    with pytest.raises(CharacterError):
        Character.load(_with(tmp_path, age=17))


def test_requires_disclosure(tmp_path):
    with pytest.raises(CharacterError):
        Character.load(_with(tmp_path, ai_disclosure_line="Just me!"))


def test_allocation_matches_mix(char):
    cats = planner.allocate(char.content_mix, 100)
    assert len(cats) == 100
    assert cats.count("yoga") == 30 and cats.count("gym") == 25


def test_validation_plan_covers_categories(char):
    items = planner.plan(char, 6, seed=1, validation=True)
    assert {i.category for i in items} == set(char.content_mix)


def test_prompt_contains_identity_and_format(char):
    item = planner.plan(char, 1, seed=3)[0]
    assert "freckles" in item.prompt
    assert "9:16 vertical." in item.prompt
    assert "No distorted hands" in item.prompt


def test_caption_always_disclosed(char, monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    text = captions.make_caption(char, "yoga", "stretches", seed=1)
    assert char.ai_disclosure_line in text
    assert "#aiinfluencer" in text


def test_queue_enforces_order(tmp_path):
    q = Queue(tmp_path / "db.sqlite")
    i = q.add(day="2026-01-01", category="yoga")
    with pytest.raises(WorkflowError):
        q.advance(i, "approved")          # cannot skip review steps
    for step in ["generated", "qc_passed", "edited", "captioned", "approved", "published"]:
        q.advance(i, step)
    assert q.get(i)["status"] == "published"
