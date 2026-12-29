#!/usr/bin/env python3
"""
monitoring/ (#761): the Zabbix templates and the Grafana dashboard an operator
imports without a box at hand, held to the programs that write them and to
the template the dashboard reads.

Each shown red by a mutation:

  * every file is its generator's output, byte for byte (mutation: edit a
    panel title in the shipped dashboard alone);
  * the 7.0 file is the template the box prints, with the product's number
    in place of @PEN@ (mutation: a stale 7.0 file after a template change);
  * the 6.0 file has the three things a Zabbix 6.0.12 refused changed:
    no `vendor`, `parameters` on every preprocessing step, and the stock
    group's UUID under `groups` (mutation: drop setdefault("parameters"));
    and it carries the same items, rules, prototypes and triggers as 7.0;
  * every item a dashboard panel asks Zabbix for is an item or a prototype
    the template has (mutation: rename "CGNAT: sessions" in the template);
  * the shipped dashboards open on no installation's selection and name no
    datasource but the variable (mutation: a --current left in the file);
  * every pt-BR label is a translation of one the dashboard uses, and every
    label has one (mutation: delete a key from labels.pt-BR.json).

The 6.0 file was compared, with configuration.importcompare, against the
template imported into a production Zabbix 6.0.12: the same objects by UUID.
The differences were only defaults it leaves unwritten and where the triggers
of two items are written. That is the evidence for Zabbix's schema, and
nothing here can stand in for it.
"""
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src", "prismash"))
from system import PRODUCT_PEN  # noqa: E402

ZGEN = os.path.join(REPO, "tools", "zabbix-template.py")
GGEN = os.path.join(REPO, "tools", "grafana-dashboard.py")
MON = os.path.join(REPO, "monitoring")
fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print("  FAIL:", msg)
    else:
        print("  [ ok ]", msg)


def run(*args):
    """What `python3 <args>` prints, or None if it fails."""
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def objects(tpl):
    """(kind, uuid) of each object a template holds."""
    out = set()
    for i in tpl.get("items", []):
        out.add(("item", i["uuid"]))
        out |= {("trigger", t["uuid"]) for t in i.get("triggers", [])}
    for r in tpl.get("discovery_rules", []):
        out.add(("rule", r["uuid"]))
        for p in r.get("item_prototypes", []):
            out.add(("prototype", p["uuid"]))
            out |= {("trigger", t["uuid"]) for t in p.get("trigger_prototypes", [])}
        out |= {("trigger", t["uuid"]) for t in r.get("trigger_prototypes", [])}
    out |= {("valuemap", v["uuid"]) for v in tpl.get("valuemaps", [])}
    return out


def steps_of(o):
    """Every preprocessing step anywhere in `o`."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "preprocessing":
                yield from v
            else:
                yield from steps_of(v)
    elif isinstance(o, list):
        for v in o:
            yield from steps_of(v)


def item_filters(o):
    """Every target's item filter anywhere in the dashboard `o`."""
    if isinstance(o, dict):
        if "item" in o and isinstance(o["item"], dict) and "refId" in o:
            yield o["item"]["filter"]
        for v in o.values():
            yield from item_filters(v)
    elif isinstance(o, list):
        for v in o:
            yield from item_filters(v)


def matches(flt, names):
    """Whether the Zabbix plugin's item filter `flt` selects one of `names`."""
    if flt.startswith("/") and flt.endswith("/"):
        rx = re.compile(flt[1:-1].replace("${interface:regex}", ".*"))
        return any(rx.search(n) for n in names)
    return flt in names


# ------------------------------------------------------------------ Zabbix
print("=== the Zabbix files are the generator's output ===")
files = {}
for ver, args in (("7.0", ()), ("6.0", ("--zabbix", "6.0"))):
    path = os.path.join(MON, "zabbix", f"prisma-routing-zabbix-{ver}.json")
    shipped = open(path).read()
    check(run(ZGEN, "--pen", PRODUCT_PEN, *args) == shipped,
          f"monitoring/zabbix/prisma-routing-zabbix-{ver}.json is "
          f"`tools/zabbix-template.py --pen {PRODUCT_PEN}{' ' if args else ''}"
          f"{' '.join(args)}`: regenerate it rather than editing it")
    files[ver] = json.loads(shipped)["zabbix_export"]

box = open(os.path.join(REPO, "appliance", "prisma-routing-zabbix.json.in")).read()
check(box.replace('"@PEN@"', json.dumps(PRODUCT_PEN))
      == open(os.path.join(MON, "zabbix", "prisma-routing-zabbix-7.0.json")).read(),
      "the 7.0 file is what `show snmp zabbix-template` prints on a box with "
      "the product's number")
check(run(ZGEN, "--pen", "x1") is None and run(ZGEN, "--zabbix", "5.4") is None,
      "a number that is not one, and a Zabbix it does not write, are refused")

print("\n=== the 6.0 file is what a Zabbix 6.0 imported ===")
z6, z7 = files["6.0"], files["7.0"]
t6, t7 = z6["templates"][0], z7["templates"][0]
check(z6["version"] == "6.0" and "template_groups" not in z6,
      "version 6.0, with groups and not template_groups")
check(z6["groups"] == [{"uuid": "36bff6c29af64692839d077febfc7079",
                        "name": "Templates/Network devices"}],
      "the group is 6.0's own Templates/Network devices, by its UUID")
check("vendor" not in t6 and "vendor" in t7, "no vendor tag in 6.0")
s6 = list(steps_of(t6))
check(s6 and all("parameters" in s for s in s6),
      f"each of the {len(s6)} preprocessing steps has parameters")
check(any("parameters" not in s for s in steps_of(t7)),
      "and the 7.0 file still leaves them out, so the rewrite is doing work")
check(objects(t6) == objects(t7) and len(objects(t6)) > 200,
      f"the same {len(objects(t6))} items, rules, prototypes, triggers and "
      "value maps as 7.0")
check({m["macro"]: m["value"] for m in t6["macros"]}["{$PRISMA.PEN}"] == PRODUCT_PEN,
      "{$PRISMA.PEN} is the product's number")

# ------------------------------------------------------------------ Grafana
print("\n=== the dashboards are the generator's output ===")
dash = {}
for lang, name in (("en", "prisma-routing-grafana.json"),
                   ("pt-BR", "prisma-routing-grafana.pt-BR.json")):
    shipped = open(os.path.join(MON, "grafana", name)).read()
    check(run(GGEN, "--lang", lang) == shipped,
          f"monitoring/grafana/{name} is `tools/grafana-dashboard.py --lang "
          f"{lang}`: regenerate it rather than editing it")
    dash[lang] = json.loads(shipped)

print("\n=== every item a panel asks for is one the template has ===")
names = set()
for i in t7["items"]:
    names.add(i["name"])
for r in t7["discovery_rules"]:
    for p in r["item_prototypes"]:
        names.add(re.sub(r"\{#[A-Z0-9_]+\}", "7", p["name"]))
flts = sorted(set(item_filters(dash["en"])) - {""})
missing = [f for f in flts if not matches(f, names)]
check(len(flts) > 20 and not missing,
      f"{len(flts)} item filters, each selecting an item of the template"
      + (f"; none for {missing}" if missing else ""))
check(not matches("/^CGNAT: sessionz$/", names) and not matches("CGNAT: sessionz", names),
      "and a filter for an item the template does not have selects nothing")
iv = [v for v in dash["en"]["templating"]["list"] if v["name"] == "interface"][0]
check(matches(iv["query"]["item"], names),
      "the interface variable reads an item the template discovers")

print("\n=== the shipped files name no installation ===")
for lang, d in dash.items():
    cur = {v["name"]: v["current"] for v in d["templating"]["list"]}
    check(cur == {"datasource": {}, "group": {}, "host": {},
                  "interface": {"text": "All", "value": "$__all"}},
          f"{lang}: it opens on no datasource, group or host, and all interfaces")
    uids = set(re.findall(r'"uid": "([^"]*)"', json.dumps(d)))
    check(uids == {"${datasource}", "prisma-routing"},
          f"{lang}: the only datasource it names is the variable")
    check("__requires" in d and "id" not in d,
          f"{lang}: shaped for the import screen, with no id of a Grafana's own")
api = json.loads(run(GGEN, "--api", "m", "--current",
                     '{"host": {"text": "h", "value": "h"}}'))
check(api["message"] == "m" and api["overwrite"] is True
      and api["dashboard"]["templating"]["list"][2]["current"]["value"] == "h",
      "--api wraps it for /api/dashboards/db, and --current sets the selection")

print("\n=== the translation ===")
en, pt = dash["en"], dash["pt-BR"]
check(len(en["panels"]) == len(pt["panels"])
      and [p["gridPos"] for p in en["panels"]] == [p["gridPos"] for p in pt["panels"]],
      "the two dashboards have the same panels in the same places")
check(sorted(item_filters(en)) == sorted(item_filters(pt)),
      "and ask Zabbix for the same items: only the labels are translated")
titles = [p["title"] for p in pt["panels"]]
check("Tráfego" in titles and "Traffic" not in titles, "pt-BR is translated")
table = json.load(open(os.path.join(MON, "grafana", "labels.pt-BR.json")))
gen = {"__file__": GGEN, "__name__": "grafana_dashboard"}
exec(compile(open(GGEN).read(), GGEN, "exec"), gen)
t = gen["Labels"](dict(table))
gen["dashboard"](t, "", {})
check(not t.missing and not t.unused(),
      f"each of the {len(t.asked)} labels has a translation, and each "
      "translation a label")
t = gen["Labels"]({k: v for k, v in table.items() if k != "Traffic"})
gen["dashboard"](t, "", {})
check(t.missing == ["Traffic"], "a label with no translation is found")
t = gen["Labels"](dict(table, Extra="x"))
gen["dashboard"](t, "", {})
check(t.unused() == ["Extra"], "and so is a translation of nothing")

print(f"\n{'ALL TESTS PASSED' if not fail else str(fail) + ' FAILURES'}")
sys.exit(1 if fail else 0)
