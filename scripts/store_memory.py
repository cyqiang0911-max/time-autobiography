#!/usr/bin/env python3
"""时光自传 — 记忆存储引擎（v2 支持人物图谱）"""

import json
import sys
import os
from datetime import datetime

MEMORY_FILE = os.path.expanduser("~/ai-agent/时光自传/data/memories.json")


def auto_detect_relationship(name):
    """从称呼推断关系"""
    mapping = {
        "老婆": "配偶", "媳妇": "配偶", "妻子": "配偶", "太太": "配偶", "爱人": "配偶",
        "老公": "配偶", "丈夫": "配偶", "先生": "配偶",
        "女儿": "子女", "闺女": "子女", "丫头": "子女",
        "儿子": "子女", "小子": "子女",
        "爸爸": "父母", "老爸": "父母", "爸": "父母", "父亲": "父母",
        "妈妈": "父母", "老妈": "父母", "妈": "父母", "母亲": "父母",
        "奶奶": "祖父母", "爷爷": "祖父母", "姥姥": "祖父母", "姥爷": "祖父母", "外婆": "祖父母", "外公": "祖父母",
        "客户": "客户", "甲方": "客户",
        "同事": "同事", "领导": "同事", "老板": "同事",
        "朋友": "朋友", "哥们": "朋友", "闺蜜": "朋友", "兄弟": "朋友",
        "老师": "老师", "同学": "同学",
    }
    return mapping.get(name, "")


def store(memory_unit: dict) -> tuple:
    """追加一条记忆，自动更新人物图谱，返回 (记忆ID, 关联的人物列表)"""
    mid = f"mem_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    memory_unit["id"] = mid
    memory_unit["timestamp"] = datetime.now().isoformat()

    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"profile": {}, "people": {}, "memories": [], "stats": {"total": 0, "total_words": 0}}

    data["memories"].append(memory_unit)

    # 更新人物图谱
    linked_people = []
    people = data.setdefault("people", {})
    for person_name in memory_unit.get("people", []):
        if person_name not in people:
            rel = auto_detect_relationship(person_name)
            people[person_name] = {
                "name": person_name,
                "relationship": rel,
                "notes": "",
                "first_mentioned": datetime.now().isoformat(),
                "mention_count": 1,
                "memories": [mid]
            }
        else:
            people[person_name]["mention_count"] += 1
            people[person_name]["memories"].append(mid)
        linked_people.append({
            "name": person_name,
            "relationship": people[person_name]["relationship"]
        })

    # 更新统计
    stats = data["stats"]
    stats["total"] = len(data["memories"])
    stats["total_words"] = sum(
        len(str(m.get("event", ""))) + len(str(m.get("reflection", ""))) + len(str(m.get("quote", "")))
        for m in data["memories"]
    )
    stats["last_memory"] = memory_unit["timestamp"]
    if stats.get("first_memory") is None:
        stats["first_memory"] = memory_unit["timestamp"]

    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return mid, linked_people


if __name__ == "__main__":
    memory = json.load(sys.stdin)
    mid, linked = store(memory)

    # 输出结果
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        stats = json.load(f)["stats"]
    result = {
        "status": "ok",
        "id": mid,
        "total": stats["total"],
        "linked_people": linked
    }
    print(json.dumps(result, ensure_ascii=False))
