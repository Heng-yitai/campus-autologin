# -*- coding: utf-8 -*-
"""school.json 的加载与容错测试。

为什么要单独测：换学校的人不会改源码，只会编辑这个 JSON。
它要是读坏了、或者端口写成 0 还能照常跑，别人的配置就成了谜。
所以这里把「合法覆盖 / 部分覆盖 / 坏文件 / 越界值」都钉死。

每个用例单开一个子进程：campus_login 在 import 时就把配置读进模块常量，
同进程里换文件测不出第二次的效果。

用法：
    python scripts/test_school_config.py
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(ROOT, "school.json")
PY = sys.executable

DEFAULT = {
    "portal_host": "192.168.0.252",
    "portal_port": 801,
    "ssids": ["6#SS-WiFi", "FYLG-WIFI"],
    "warn": False,
}

CASES = [
    ("没有 school.json → 全用默认", None, DEFAULT),
    ("完整配置 → 全部覆盖", {
        "name": "某某大学", "portal_host": "10.1.2.3", "portal_port": 8080,
        "login_path": "/eportal/portal/login",
        "logout_path": "/eportal/portal/logout",
        "ssids": ["XXU-WIFI", "XXU-LIB"], "js_version": "4.2"}, {
        "portal_host": "10.1.2.3", "portal_port": 8080,
        "ssids": ["XXU-WIFI", "XXU-LIB"], "warn": False}),
    ("只写一项 → 其余保持默认", {"ssids": ["只有这一个"]}, {
        "portal_host": "192.168.0.252", "portal_port": 801,
        "ssids": ["只有这一个"], "warn": False}),
    ("坏 JSON → 退回默认并告警", "{这不是json", DEFAULT | {"warn": True}),
    ("端口越界（0）→ 忽略该项", {"portal_port": 0}, DEFAULT),
    ("端口越界（70000）→ 忽略该项", {"portal_port": 70000}, DEFAULT),
    ("ssids 是空数组 → 忽略，保留默认", {"ssids": []}, DEFAULT),
    ("ssids 混入空串 → 只留有效项", {"ssids": ["  ", "A", ""]},
     {"portal_host": "192.168.0.252", "portal_port": 801,
      "ssids": ["A"], "warn": False}),
    ("login_path 不以下划线开头 → 忽略该项", {"login_path": "eportal/login"},
     DEFAULT),
    ("最外层是数组 → 退回默认并告警", "[1,2,3]", DEFAULT | {"warn": True}),
]

PROBE = (
    "import sys, json;sys.path.insert(0, r'%(root)s');"
    "import campus_login as C;"
    "print(json.dumps({'portal_host':C.PORTAL_HOST,'portal_port':C.PORTAL_PORT,"
    "'ssids':list(C.CAMPUS_SSIDS),'login':C.LOGIN_PATH,"
    "'warn':C._SCHOOL_WARN is not None},ensure_ascii=False))"
) % {"root": ROOT}

# 向导写盘走的是 save_school_profile：只覆盖传进去的字段，别把用户
# 手写的其他项冲掉。这里跑一遍「写 → 重新读」确认合并行为。
SAVE_PROBE = (
    "import sys, json;sys.path.insert(0, r'%(root)s');"
    "import campus_login as C;"
    "C.save_school_profile({'portal_host':'1.2.3.4','portal_port':8080,"
    "'ssids':['X']});"
    "p, w = C.load_school_profile();"
    "print(json.dumps({'host':p['portal_host'],'port':p['portal_port'],"
    "'ssids':p['ssids'],'name':p['name'],'login':p['login_path'],"
    "'warn':w is not None},ensure_ascii=False))"
) % {"root": ROOT}


def main():
    if os.path.exists(CFG):
        os.remove(CFG)          # 别拿本机真实配置当测试输入

    ok = True
    for name, content, want in CASES:
        if content is None:
            if os.path.exists(CFG):
                os.remove(CFG)
        else:
            with open(CFG, "w", encoding="utf-8") as f:
                f.write(content if isinstance(content, str)
                        else json.dumps(content, ensure_ascii=False))

        proc = subprocess.run([PY, "-c", PROBE], capture_output=True)
        if proc.returncode != 0:
            print("  FAIL  %s" % name)
            print(proc.stderr.decode("utf-8", "replace")[-400:])
            ok = False
            continue

        got = json.loads(proc.stdout.decode("utf-8").strip().splitlines()[-1])
        bad = [k for k in want if got.get(k) != want[k]]
        print(("  OK    " if not bad else "  FAIL  ") + name)
        if bad:
            ok = False
            for k in bad:
                print("         %-11s 期望 %r 实得 %r" % (k, want[k], got.get(k)))

    if os.path.exists(CFG):
        os.remove(CFG)

    # ── 向导写盘：只覆盖传进去的字段 ──────────────────────────
    proc = subprocess.run([PY, "-c", SAVE_PROBE], capture_output=True)
    if proc.returncode != 0:
        print("  FAIL  向导写盘 → 读回")
        print(proc.stderr.decode("utf-8", "replace")[-400:])
        ok = False
    else:
        got = json.loads(proc.stdout.decode("utf-8").strip().splitlines()[-1])
        want = {"host": "1.2.3.4", "port": 8080, "ssids": ["X"],
                "name": "阜阳理工学院", "login": "/eportal/portal/login",
                "warn": False}
        bad = [k for k in want if got.get(k) != want[k]]
        print(("  OK    " if not bad else "  FAIL  ") + "向导写盘只覆盖传入字段，其余保留")
        if bad:
            ok = False
            for k in bad:
                print("         %-6s 期望 %r 实得 %r" % (k, want[k], got.get(k)))

    if os.path.exists(CFG):
        os.remove(CFG)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
