#!/usr/bin/env python3
"""时光自传 — 人物图谱管理器"""

import json
import os
from datetime import datetime

DB = os.path.expanduser("~/ai-agent/时光自传/data/memories.json")
PEOPLE_FILE = os.path.expanduser("~/ai-agent/时光自传/data/people.json")

RELATIONSHIP_TYPES = [
    "配偶", "子女", "父母", "兄弟姐妹", "祖父母",
    "朋友", "同事", "客户", "领导", "下属",
    "老师", "同学", "邻居", "伴侣", "亲戚",
    "其他"
]


def load_db():
    with open(DB, "r", encoding="utf-8") as f:
        return json.load(f)


def save_db(data):
    with open(DB, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_person(name, relationship="", notes=""):
    """添加或更新一个人物"""
    data = load_db()
    people = data.setdefault("people", {})

    if name not in people:
        people[name] = {
            "name": name,
            "relationship": relationship,
            "notes": notes,
            "first_mentioned": datetime.now().isoformat(),
            "mention_count": 1,
            "memories": []
        }
    else:
        people[name]["mention_count"] += 1
        if relationship and not people[name]["relationship"]:
            people[name]["relationship"] = relationship
        if notes:
            people[name]["notes"] = notes

    save_db(data)
    return people[name]


def link_memory_to_person(memory_id, person_name):
    """将记忆关联到人物"""
    data = load_db()
    if person_name in data.get("people", {}):
        if memory_id not in data["people"][person_name]["memories"]:
            data["people"][person_name]["memories"].append(memory_id)
    save_db(data)


def auto_detect_relationship(name, context=""):
    """从称呼和上下文自动推断关系"""
    name_lower = name.lower()
    context_lower = context.lower()

    # 从称呼推断
    if name_lower in ["老婆", "媳妇", "妻子", "太太", "爱人"]:
        return "配偶"
    if name_lower in ["老公", "丈夫", "先生"]:
        return "配偶"
    if name_lower in ["女儿", "闺女", "丫头", "孩子"]:
        return "子女"
    if name_lower in ["儿子", "小子"]:
        return "子女"
    if name_lower in ["爸爸", "老爸", "爸", "父亲"]:
        return "父母"
    if name_lower in ["妈妈", "老妈", "妈", "母亲"]:
        return "父母"
    if name_lower in ["奶奶", "爷爷", "姥姥", "姥爷", "外婆", "外公"]:
        return "祖父母"
    if name_lower in ["客户", "甲方"]:
        return "客户"
    if name_lower in ["同事", "领导", "老板"]:
        return "同事"
    if name_lower in ["朋友", "哥们", "闺蜜", "兄弟", "姐妹"]:
        return "朋友"

    # 从上下文推断
    if "一起长大" in context_lower or "发小" in context_lower:
        return "朋友"
    if "教我" in context_lower or "老师" in context_lower:
        return "老师"
    if "同事" in context_lower or "一起工作" in context_lower:
        return "同事"

    return ""


if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"

    if cmd == "add":
        name = sys.argv[2]
        rel = sys.argv[3] if len(sys.argv) > 3 else ""
        notes = sys.argv[4] if len(sys.argv) > 4 else ""
        result = add_person(name, rel, notes)
        print(json.dumps(result, ensure_ascii=False))

    elif cmd == "detect":
        name = sys.argv[2]
        context = sys.argv[3] if len(sys.argv) > 3 else ""
        rel = auto_detect_relationship(name, context)
        print(rel if rel else "其他")

    elif cmd == "list":
        data = load_db()
        people = data.get("people", {})
        for name, info in people.items():
            rel = info.get("relationship", "未知")
            count = info.get("mention_count", 0)
            print(f"{name} ({rel}, 提及 {count} 次)")

    elif cmd == "graph":
        data = load_db()
        people = data.get("people", {})
        profile = data.get("profile", {})
        user_name = profile.get("name", "我")
        print(f"# {user_name} 的人物关系图\n")
        for name, info in people.items():
            rel = info.get("relationship", "未知")
            notes = info.get("notes", "")
            detail = f" — {notes}" if notes else ""
            print(f"- {name} → {rel}{detail}")
