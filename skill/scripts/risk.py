#!/usr/bin/env python3
"""AI context-degradation risk score v2 (2026-12-22 audit recalibration).
Baseline ~70k tokens (system/memory/skills) is subtracted so fresh chats
score green instead of yellow; load weight raised so 70 is reached before
compaction. load=(used-70000)/(trigger-70000).
score = 75*load + 10*min(turns/200,1) + 10*min(topics/7,1) + 5*min(conflicts/3,1)
"""
import argparse, json
BASELINE = 70000
def score(used, trigger, turns=0, topics=1, conflicts=0, mode="standard"):
    span = max(trigger - BASELINE, 1)
    load = min(max((used - BASELINE) / span, 0.0), 1.0)
    raw = (75 * load + 10 * min(turns / 200, 1.0)
           + 10 * min(topics / 7, 1.0) + 5 * min(conflicts / 3, 1.0))
    factor = {"loose": 0.85, "standard": 1.0, "strict": 1.15}[mode]
    s = round(min(raw * factor, 100), 1)
    level, action = (
        ("绿", "放心使用") if s < 25 else
        ("黄", "确认关键指令") if s < 45 else
        ("橙", "准备交接文档") if s < 65 else
        ("红", "建议开新聊并交接") if s < 85 else
        ("紫", "优先保存进度并切换"))
    return {"score": s, "level": level, "action": action,
            "load_to_compaction_pct": round(min(used/trigger,1)*100, 1) if trigger else 0}
if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--used", type=int, required=True)
    p.add_argument("--trigger", type=int, default=272000)
    p.add_argument("--turns", type=int, default=0)
    p.add_argument("--topics", type=int, default=1)
    p.add_argument("--conflicts", type=int, default=0)
    p.add_argument("--mode", choices=["loose", "standard", "strict"], default="standard")
    print(json.dumps(score(**vars(p.parse_args())), ensure_ascii=False))
