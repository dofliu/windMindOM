"""示範影片的投影片資料：對外 API 的真實輸出＋長跑分析的數字。python make_slides_data.py <analysis.json> <out.json>"""
import json, sys
from pathlib import Path
A = json.load(open(sys.argv[1])); D = Path(__file__).parent
api = json.load(open(D / "api_slide.json"))
rd = A["readings"]; n_per = min(v["n"] for v in rd.values())
gaps = sum(len(v["gaps_over_10s"]) for v in rd.values()); dups = sum(v["dup_ts"] for v in rd.values()); back = sum(v["backwards"] for v in rd.values())
import re
restarts = sum(1 for l in A["phases"] if re.search(r" segment \d+ up ", l)) - 1   # 第一段之後每一段都是一次重啟
a = A["assistant"]
data = {
    "date": "2026-12-10",
    "report": "docs/test-reports/2026-12-10-full-functional-test/",
    "api": api,
    "longrun": {
        "headline": f"{A['span']['days']:.1f} 個模擬天、重啟 {restarts} 次，資料都接得上",
        "cards": [
            {"v": f"{A['span']['days']:.1f} 天", "l": "模擬時間（回填 8.4 天＋倍率 200）"},
            {"v": f"{restarts} 次", "l": "停機後重啟（正常停止 2、強制關閉 2、容器重啟 1）"},
            {"v": f"{n_per/1e4:.1f} 萬", "l": f"每台的讀值；缺口 {gaps}、重複 {dups}、倒退 {back}"},
            {"v": f"{a['expected_events']:,}", "l": "外部助理收到的事件，和資料庫逐筆相同" if a['missing_vs_db'] == a['extra_vs_db'] == 0 else f"外部助理收到的事件；少 {a['missing_vs_db']}、多 {a['extra_vs_db']}"},
        ],
        "points": [
            f"故障產生器、模擬維修班、自動定檢、風場事件全開：{A['work_orders']['n']} 張工單、{sum(A['briefings'].values())} 張準備卡",
            "伺服器的錯誤 log 0 行、5xx 0 次；資料庫 quick_check ok；線上備份 2 次、還原 1 次",
            "最重要的發現：冷卻故障修好後冷卻水沒有補回，WT012 每次重啟就再跳（WMOM-20261210-13）",
        ],
    },
}
json.dump(data, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
print(json.dumps(data["longrun"], ensure_ascii=False, indent=1))
