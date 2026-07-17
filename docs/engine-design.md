# 随手记结构化引擎 — 技术设计

## 一句话
> 用户在对话中说一句生活片段 → AI 自动拆解为结构化记忆单元 → 存入时光自传数据库。

---

## 一、工作流程

```
用户输入一句话
    │
    ▼
┌─────────────┐
│ 意图判断     │ ← 这是生活记录还是普通对话？
└─────────────┘
    │ 是生活记录
    ▼
┌─────────────┐
│ LLM 结构化   │ ← 一次 API 调用，提取所有维度
└─────────────┘
    │
    ▼
┌─────────────┐
│ 自动补全     │ ← 时间戳、人物去重、情绪校准
└─────────────┘
    │
    ▼
┌─────────────┐
│ 存入 JSON    │ ← 追加到用户记忆库
└─────────────┘
    │
    ▼
┌─────────────┐
│ 即时回顾     │ ← 返回一句确认，让用户感到"被理解"
└─────────────┘
```

---

## 二、核心：结构化提取 Prompt

这是整个引擎的心脏 —— 一段精心设计的 system prompt。

### 系统 Prompt

```markdown
你是一位个人史官。用户会向你描述生活中的一个片段，你需要把它拆解成结构化数据。

## 输出格式（严格的 JSON）
{
  "event": "一句话概括这件事",
  "people": ["涉及的人名或称呼"],
  "location": "地点（如果有）",
  "emotions": [
    {"type": "情绪类型", "intensity": 0.8}
  ],
  "quote": "用户原话中值得保留的金句（如果有）",
  "reflection": "这句话背后透露的人生感悟（如果有）",
  "tags": ["标签1", "标签2"],
  "significance": 3
}

## 规则
1. event：用一句话概括核心事件，使用第一人称 "我"
2. people：提取所有提到的人物（"老婆""女儿""客户"等），不包括"我"
3. location：提取地点，没有则填 ""
4. emotions：识别 1-3 种情绪，intensity 0.1-1.0
   情绪类型从以下选择：快乐、感动、疲惫、焦虑、愤怒、平静、期待、怀念、自豪、失落、感恩、迷茫、兴奋、温暖、孤独
5. quote：保留用户的原话金句。判断标准：
   - 有画面感（"门口那棵槐树，夏天能遮住整个院子"）
   - 有情感冲击力（"她第一次叫我爸爸"）
   - 有哲理感（"工作上的困难，在家人面前什么都不是"）
   没有则填空字符串
6. reflection：这句话里有没有透露人生感悟？如 "后来才明白..." "当时觉得...现在想想..."。没有则填空字符串
7. tags：3-5 个中文标签，从以下选择或自由添加：
   家庭、亲子、爱情、友谊、工作、成长、旅行、美食、健康、学习、
   第一次、告别、遗憾、梦想、日常、自然、城市、节日、怀旧、感恩
8. significance：1-5 分，评估这件事的重要程度
   - 5：人生转折点（结婚、生子、换城市）
   - 4：重要记忆（第一次、仪式感时刻）
   - 3：值得记住的日常（有感悟或情绪的普通一天）
   - 2：轻量记录（信息性，情绪平淡）
   - 1：随手记（可能以后也不会回看）

## 示例
输入：「今天带孩子去迪士尼，她第一次坐过山车，吓得闭眼尖叫，下来后第一句话是『妈妈我还要！』」
输出：
{
  "event": "我带女儿去迪士尼，她第一次坐过山车，从害怕到兴奋",
  "people": ["女儿"],
  "location": "迪士尼",
  "emotions": [
    {"type": "快乐", "intensity": 0.9},
    {"type": "自豪", "intensity": 0.7}
  ],
  "quote": "妈妈我还要！",
  "reflection": "",
  "tags": ["家庭", "亲子", "第一次", "旅行", "快乐"],
  "significance": 4
}

输入：「今天加班到很晚，回家路上看到月亮特别圆，停下来看了两分钟」
输出：
{
  "event": "加班夜归，在路上停下来看了一会儿满月",
  "people": [],
  "location": "回家路上",
  "emotions": [
    {"type": "疲惫", "intensity": 0.6},
    {"type": "平静", "intensity": 0.8}
  ],
  "quote": "",
  "reflection": "再忙也要停下来看看月亮",
  "tags": ["工作", "日常", "自然", "平静"],
  "significance": 3
}
```

---

## 三、实现方案

### 方案：Hermes 对话内解析 + Python 存储

不需要单独部署服务。在 Hermes 对话中直接完成。

```
用户 → Hermes 对话 → skill 触发 → LLM 本地调用解析 → Python 写 JSON → 确认回复
```

### 具体步骤

#### Step 1：创建 Skill 文件

`~/.hermes/skills/time-autobiography/SKILL.md`

```markdown
---
name: time-autobiography
description: 时光自传随手记引擎。用户说生活片段，解析结构化存入。
---

# 时光自传 — 随手记引擎

## 触发条件
用户说"记一下" + 生活片段内容，或直接描述生活中的事件/感受。

## 工作流
1. 判断：这是生活记录还是普通工作/技术对话？
2. 如果是生活记录，调用结构化提取 Prompt（见下方）
3. 将提取结果追加到 /Users/chenyq/ai-agent/时光自传/data/memories.json
4. 回复用户一段温暖的确认（1-2句话）

## 结构化提取 Prompt
[上面的 Prompt]
```

#### Step 2：Python 存储脚本

`/Users/chenyq/ai-agent/时光自传/scripts/store_memory.py`

```python
import json, sys, os
from datetime import datetime

MEMORY_FILE = "/Users/chenyq/ai-agent/时光自传/data/memories.json"

def store(memory_unit):
    """追加一条记忆到数据库"""
    # 添加元数据
    memory_unit["id"] = f"mem_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    memory_unit["timestamp"] = datetime.now().isoformat()
    
    # 读取现有数据
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, 'r') as f:
            data = json.load(f)
    else:
        data = {"memories": [], "stats": {"total": 0}}
    
    # 追加
    data["memories"].append(memory_unit)
    data["stats"]["total"] += 1
    
    # 写回
    with open(MEMORY_FILE, 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return memory_unit["id"]

if __name__ == "__main__":
    # 从 stdin 读取 JSON
    memory = json.load(sys.stdin)
    mid = store(memory)
    print(json.dumps({"status": "ok", "id": mid}))
```

#### Step 3：调用链

在 Hermes 对话中的一次完整调用：

```
1. 用户在对话中说：
   "记一下：今天方案被客户怼了，心情很差。晚上老婆做了一桌子菜"

2. Agent 调用 LLM（system = 结构化提取 Prompt, user = 用户原话）
   返回 JSON

3. Agent 执行：
   echo '{"event":"方案被怼后得到家庭慰藉",...}' | python3 scripts/store_memory.py

4. Agent 回复用户：
   "已记录 💾 有时候工作的不顺利，会被一顿家常菜治愈。今晚好好休息。"
```

---

## 四、进阶功能

### A. 人物图谱自动维护
```python
# 每次存储时，更新人物列表
def update_people_index(memory):
    for person in memory["people"]:
        add_to_people_graph(person, memory["id"])
```

### B. 情绪日历
```python
# 每天自动统计情绪分布
# 输出：周/月情绪热力图
```

### C. 「去年今日」
```python
# 查询一年前的今天有哪些记忆
# 主动推送给用户
```

### D. 主题聚类
```python
# 所有 #亲子 标签的记忆，按时间线排列
# 一键导出为「我和孩子的故事」
```

---

## 五、开发计划

| 步骤 | 做什么 | 预估 |
|------|--------|------|
| 1 | 写结构化提取 Prompt + 测试 10 条 | 30 分钟 |
| 2 | 写 store_memory.py | 15 分钟 |
| 3 | 创建 time-autobiography skill | 20 分钟 |
| 4 | 端到端测试：说一句话 → 存入 JSON | 15 分钟 |
| 5 | 打磨 Prompt（调整标签/情绪/金句质量） | 1 小时 |

总开发时间：**2-3 小时**即可完成 P0。
