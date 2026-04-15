"""本文件用于验证景区名称匹配函数的最小行为。"""

from app.tools.implementations.query_inventory import (
    match_scenic_name,
    normalize_name,
)


def _scenic(sid: int, name: str) -> dict:
    return {"id": sid, "scenicName": name}


def test_standard_name_exact_match():
    scenic_list = [_scenic(1, "West Lake Scenic Area")]

    matched, reason = match_scenic_name("West Lake Scenic Area", scenic_list)

    assert matched is not None
    assert matched["id"] == 1
    assert reason == "exact"


def test_normalized_match_with_case_and_suffix():
    scenic_list = [_scenic(1, "West Lake Scenic Area")]

    matched, reason = match_scenic_name("  WEST LAKE scenic area ", scenic_list)

    assert matched is not None
    assert matched["id"] == 1
    assert reason == "exact"


def test_alias_match_for_chinese_short_name():
    scenic_list = [_scenic(1, "West Lake Scenic Area")]

    matched, reason = match_scenic_name("西湖", scenic_list)

    assert matched is not None
    assert matched["id"] == 1
    assert reason == "alias"


def test_contains_match_unique_hit():
    scenic_list = [_scenic(1, "West Lake Scenic Area")]

    matched, reason = match_scenic_name("west lake scenic", scenic_list)

    assert matched is not None
    assert matched["id"] == 1
    assert reason == "contains"


def test_no_match_returns_none():
    scenic_list = [_scenic(1, "West Lake Scenic Area")]

    matched, reason = match_scenic_name("不存在的景区", scenic_list)

    assert matched is None
    assert reason == "no_match"


def test_ambiguous_match_returns_ambiguous_reason():
    scenic_list = [
        _scenic(1, "West Lake Scenic Area"),
        _scenic(2, "West Lake Park"),
    ]

    matched, reason = match_scenic_name("west lake", scenic_list)

    assert matched is None
    assert reason == "ambiguous"


def test_normalize_name_handles_weak_suffix_and_spaces():
    assert normalize_name("  西湖景区  ") == "西湖"
    assert normalize_name("West Lake Scenic Area") == "west lake"

