"""即時模擬的 OPC UA server（WMOM_OPCUA_ENABLE）：匿名讀、唯讀、不帶內部量、事件碼陣列。"""
import asyncio, json, sys
sys.path.insert(0, '.'); sys.path.insert(0, '/workspace/windMindOM/modules/monitoring'); sys.path.insert(0, '/workspace/windMindOM')
from verify_a_lib import A
from asyncua import Client, ua
from server import opcua_server as ou
from server import scenario_pack as sp
EP = "opc.tcp://127.0.0.1:4853/windmindom/"
async def main():
    res = {}
    async with Client(EP) as c:
        idx = await c.get_namespace_index(ou.NAMESPACE_URI); res["namespace_index"] = idx
        cols = sp.pack_columns(); byname = {}
        for x in cols:
            for v in list(vars(x.tag).values()) + [x.name]:
                if isinstance(v, str): byname.setdefault(v, x)
        res["pack_columns"] = len(cols)
        ok = bad = 0; missing = []
        for col in cols:
            try:
                dv = await c.get_node(ua.NodeId(ou.value_item_id("WT001", col), idx)).read_data_value(raise_on_bad_status=False); ok += 1
            except Exception as e:
                bad += 1; missing.append(str(col)[:40])
        res["wt001_nodes_readable"] = ok; res["wt001_nodes_missing"] = missing[:8]
        # 和 REST 的即時值比（同一秒附近）
        ts = A("GET", "/api/turbines")[1]; t = (ts if isinstance(ts, list) else ts["turbines"])[0]; tags = t.get("scadaTags") or {}
        cmp = {}
        for col in ("WTUR_TurSt", "WTUR_TotPwrAt", "WROT_RotSpd", "WMET_WSpeedNac", "WGEN_GnBrgTmp1"):
            v = (await c.get_node(ua.NodeId(ou.value_item_id("WT001", byname[col]), idx)).read_data_value(raise_on_bad_status=False)).Value.Value
            cmp[col] = (round(float(v), 2) if v is not None else None, round(float(tags.get(col)), 2) if tags.get(col) is not None else None)
        res["opcua_vs_rest"] = cmp
        # 內部量不能有節點
        leaks = []
        objs = c.nodes.objects; seen = 0
        async def walk(n, depth=0):
            nonlocal seen
            for ch in await n.get_children():
                nid = ch.nodeid
                if nid.NamespaceIndex != idx: continue
                seen += 1; sid = str(nid.Identifier)
                for tagname in sp.MODEL_INTERNAL_TAGS:
                    if tagname in sid or tagname.split("_", 1)[-1] in sid.split("_"): leaks.append(sid)
                if depth < 3: await walk(ch, depth + 1)
        await walk(objs)
        res["nodes_browsed"] = seen; res["internal_tags_exposed"] = leaks[:10]; res["internal_tags_known"] = len(sp.MODEL_INTERNAL_TAGS)
        # 唯讀
        try:
            await c.get_node(ua.NodeId(ou.value_item_id("WT001", byname["WTUR_TotPwrAt"]), idx)).write_value(ua.DataValue(ua.Variant(1.0, ua.VariantType.Float)))
            res["write"] = "ACCEPTED (不應該)"
        except Exception as e:
            res["write"] = "refused: " + type(e).__name__ + " " + str(e)[:60]
        # 事件碼陣列
        for name in ("ActiveAlarm", "ActiveTrip1", "ActiveTrip2"):
            try:
                vals = [(await c.get_node(ua.NodeId(f"Z72.H07.Z72PLC__{name}[{i}]", idx)).read_value()) for i in range(3)]
                res[f"WT007 {name}[0..2]"] = vals
            except Exception as e:
                res[f"WT007 {name}"] = "err " + str(e)[:60]
        try: res["status_node"] = str((await c.get_node(ua.NodeId("WindMindOM.Status", idx)).read_value()))[:120]
        except Exception as e: res["status_node"] = "err " + str(e)[:60]
    # WT007 目前的 PLC 事件（管理端）對照
    t7 = next(x for x in (ts if isinstance(ts, list) else ts["turbines"]) if x["turbineId"] == "WT007")
    res["WT007 REST"] = {"turState": t7.get("turState"), "activeFaults": [(f.get("trip_code"), f.get("tripped")) for f in (t7.get("activeFaults") or [])]}
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
asyncio.run(main())
