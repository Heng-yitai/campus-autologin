# -*- coding: utf-8 -*-
"""设置学校向导（school_setup）的流程测试。

为什么值得单测：这是别的学校同学唯一的入口。它要是答完不写文件、
或者写错字段，用户会以为"这东西对外校根本不能用"，
而且不会有任何报错 —— 最坏的一种失败。

做法：把 input 换成预设应答、把控制台和连通性检查换成空实现，
只验证「问答 → 合并 → 写盘」这条链路。

用法：
    python scripts/test_wizard.py
"""
import builtins
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import campus_login as C                      # noqa: E402

CFG = C.SCHOOL_FILE
REAL_INPUT = builtins.input

# 向导会开控制台、探端口，这两件事在测试里没意义
C._open_console = lambda title: (None, True, False)
C._tcp_alive = lambda *a, **k: True
C.get_current_ssid = lambda: "测试热点"


def run(name, answers, expect, portals=None):
    if os.path.exists(CFG):
        os.remove(CFG)
    if portals is not None:
        C.discover_portals = lambda *a, **k: portals

    seq = iter(answers)
    builtins.input = lambda *a, **k: (print(*a), next(seq))[1]
    try:
        ok = C.school_setup()
    finally:
        builtins.input = REAL_INPUT

    # 用户答 n：期望不写文件、返回 False
    if expect.pop("__no_file__", False):
        good = (not ok) and not os.path.exists(CFG)
        if os.path.exists(CFG):
            os.remove(CFG)
        print(("  OK    " if good else "  FAIL  ") + name)
        return good

    if not ok or not os.path.exists(CFG):
        print("  FAIL  " + name + "（没有生成 school.json）")
        return False

    data = json.load(open(CFG, encoding="utf-8"))
    os.remove(CFG)
    bad = ["%s 期望 %r 实得 %r" % (k, v, data.get(k))
           for k, v in expect.items() if data.get(k) != v]
    print(("  OK    " if not bad else "  FAIL  ") + name)
    for b in bad:
        print("         " + b)
    return not bad


def main():
    ok = True

    ok &= run("1 手动填地址 + 端口",
              ["", "10.1.1.1", "801", "y", ""],
              {"portal_host": "10.1.1.1", "portal_port": 801,
               "ssids": ["6#SS-WiFi", "FYLG-WIFI"],
               "login_path": "/eportal/portal/login"})

    ok &= run("2 回车触发探测 → 选第 1 个",
              ["测试校园网", "", "1", "y", ""],
              {"portal_host": "10.9.9.9", "portal_port": 801,
               "ssids": ["测试校园网"]},
              portals=[("10.9.9.9", 801, 2), ("10.9.9.9", 80, 1)])

    ok &= run("3 选第 2 个（8080 端口那条）",
              ["校园A,校园B", "", "2", "y", ""],
              {"portal_host": "2.2.2.2", "portal_port": 8080,
               "ssids": ["校园A", "校园B"]},
              portals=[("1.1.1.1", 801, 0), ("2.2.2.2", 8080, 2)])

    ok &= run("4 探测为空 → 手动补填",
              ["", "", "3.3.3.3", "y", ""],
              {"portal_host": "3.3.3.3", "portal_port": 801},
              portals=[])

    ok &= run("5 中文逗号分隔 Wi-Fi 名",
              ["校园甲，校园乙", "4.4.4.4", "801", "y", ""],
              {"ssids": ["校园甲", "校园乙"]})

    ok &= run("6 回答 n → 不写文件、返回 False",
              ["", "5.5.5.5", "801", "n", ""],
              {"__no_file__": True})

    print()
    print("全部通过" if ok else "有失败项")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
