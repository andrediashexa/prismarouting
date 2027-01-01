#!/usr/bin/env python3
"""
The Grafana dashboard for Prisma Routing (#761), over the Zabbix template
tools/zabbix-template.py writes, written out as monitoring/grafana/:

    python3 tools/grafana-dashboard.py            > monitoring/grafana/prisma-routing-grafana.json
    python3 tools/grafana-dashboard.py --lang pt-BR > monitoring/grafana/prisma-routing-grafana.pt-BR.json

It needs Grafana 9.3 or later and the Zabbix plugin (alexanderzobnin) 4.2 or
later. It was built and screenshotted on Grafana 9.3.2 with plugin 4.2.10,
against a production box on "Prisma Routing by SNMP".

NOTHING HERE NAMES ONE INSTALLATION. The datasource, the host group, the host
and the interfaces are variables. A box has however many interfaces its
operator gave it, under whatever names, so the traffic panel repeats once for
each interface the variable selects. The variable reads the interfaces off
the items the template discovered on the host. --current gives the selection
the dashboard opens on, and is for publishing it to one installation; the
shipped files have none.

    --api <message>   wraps the dashboard for POST /api/dashboards/db
                      rather than for the import screen

THE LABELS ARE ENGLISH HERE, and each has its Brazilian-Portuguese
translation in monitoring/grafana/labels.pt-BR.json, keyed by the English
text. A label with no translation stops this program, and so does a
translation no label uses, so the two cannot drift apart without a refusal.

THE LOGO is the official art, docs/brand/02-horizontal/prisma-horizontal-
negative-transparent.png. Its empty bottom margin was cropped and it was
scaled to 640 px wide, as monitoring/grafana/prisma-logo.png. The file is
inlined, so nothing has to be hosted. The SVGs in docs/brand/08-vector are a
geometric reconstruction and were rejected on sight.

WHAT THE SCREENSHOTS REFUTED, so the next edit does not undo it:
  * the series names: the datasource names a series "<host>: <item>". The
    plugin's alias functions (setAlias, replaceAlias) still left the host on
    the legend, so renameByRegex transformations strip it instead;
  * the units: the template's own unit (rps, for a per-second item) wins over
    a panel's default unit, so every panel forces its unit by an override;
  * the problems panel showed "No problems found" with three open. It needs
    application "/.*/", queryType 5, and the options at panel level;
  * a BGP state of 6 written as "established" did not fit a tile, so it reads
    "UP";
  * the worker cores sit at 100% by design, since DPDK polls without pause.
    Red bars at 100% read as an alarm, so CPU is a blue bar gauge;
  * eleven overlapping lines for the workers read as nothing, so workers and
    cores are bar gauges.
"""
import base64
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(REPO, "monitoring", "grafana")

ZBX = "alexanderzobnin-zabbix-datasource"
DS = {"type": ZBX, "uid": "${datasource}"}
GROUP = "$group"
GREEN, YELLOW, ORANGE, RED, BLUE = "green", "yellow", "orange", "red", "blue"
C_IN, C_OUT = "#73BF69", "#5794F2"


class Labels:
    """The English label, or its translation; records what was asked."""

    def __init__(self, table=None):
        self.table = table
        self.asked = set()
        self.missing = []

    def __call__(self, s):
        self.asked.add(s)
        if self.table is None:
            return s
        if s not in self.table:
            self.missing.append(s)
            return s
        return self.table[s]

    def unused(self):
        return sorted(set(self.table or ()) - self.asked)


class Ids:
    """Panel ids, 1 upwards in the order the panels are made."""

    def __init__(self):
        self.n = 0

    def __call__(self):
        self.n += 1
        return self.n


def tgt(item, ref="A"):
    return {"datasource": DS, "refId": ref, "queryType": "0",
            "group": {"filter": GROUP}, "host": {"filter": "$host"},
            "application": {"filter": ""}, "itemTag": {"filter": ""},
            "item": {"filter": item}, "functions": [],
            "options": {"showDisabledItems": False, "skipEmptyValues": False,
                        "disableDataAlignment": False,
                        "useZabbixValueMapping": False}}


def renames(*pairs):
    # The host first, then whatever the panel renames.
    out = [{"id": "renameByRegex",
            "options": {"regex": "^[^:]+: (.*)$", "renamePattern": "$1"}}]
    for r, p in pairs:
        out.append({"id": "renameByRegex",
                    "options": {"regex": r, "renamePattern": p}})
    return out


def steps(*s):
    out = [{"color": s[0], "value": None}]
    for i in range(1, len(s), 2):
        out.append({"color": s[i + 1], "value": s[i]})
    return {"mode": "absolute", "steps": out}


def vmap(pairs):
    return [{"type": "value", "options": {
        str(v): {"text": t, "color": c, "index": i}
        for i, (v, t, c) in enumerate(pairs)}}]


def ovr(name, **props):
    return {"matcher": {"id": "byName", "options": name},
            "properties": [{"id": k.replace("__", "."), "value": v}
                           for k, v in props.items()]}


def pos(x, y, w, h):
    return {"x": x, "y": y, "w": w, "h": h}


class Builder:
    """The panels, in page order."""

    def __init__(self, t):
        self.t = t
        self.nid = Ids()

    def base(self, kind, title, items, at, desc, unit, transforms):
        return {"id": self.nid(), "type": kind, "title": title,
                "datasource": DS, "description": desc, "gridPos": at,
                "targets": [tgt(it, chr(65 + i)) for i, it in enumerate(items)],
                "transformations": transforms or renames(),
                "fieldConfig": {
                    "defaults": {"unit": unit, "mappings": [],
                                 "color": {"mode": "thresholds"},
                                 "thresholds": steps(GREEN)},
                    "overrides": [{"matcher": {"id": "byRegexp", "options": ".*"},
                                   "properties": [{"id": "unit", "value": unit}]}]}}

    def stat(self, title, items, at, unit="short", desc="", th=None, maps=None,
             decimals=None, bg=False, names=False, graph=True, transforms=None,
             orientation="auto", text=None):
        p = self.base("stat", title, items, at, desc, unit, transforms)
        d = p["fieldConfig"]["defaults"]
        d["thresholds"] = th or steps(GREEN)
        d["mappings"] = maps or []
        if decimals is not None:
            d["decimals"] = decimals
        p["options"] = {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "",
                                          "values": False},
                        "colorMode": "background" if bg else "value",
                        "graphMode": "area" if graph else "none",
                        "justifyMode": "center",
                        "textMode": "value_and_name" if names else "value",
                        "orientation": orientation,
                        "text": text or {}}
        return p

    def ts(self, title, items, at, unit="short", desc="", transforms=None,
           overrides=(), fill=12, th=None, th_style="off", legend_calcs=None,
           soft_max=None, decimals=None, legend="table"):
        p = self.base("timeseries", title, items, at, desc, unit, transforms)
        d = p["fieldConfig"]["defaults"]
        d["color"] = {"mode": "palette-classic"}
        d["custom"] = {"drawStyle": "line", "lineWidth": 2, "fillOpacity": fill,
                       "gradientMode": "opacity", "showPoints": "never",
                       "spanNulls": True, "axisSoftMin": 0,
                       "thresholdsStyle": {"mode": th_style}}
        if soft_max is not None:
            d["custom"]["axisSoftMax"] = soft_max
        if th:
            d["thresholds"] = th
        if decimals is not None:
            d["decimals"] = decimals
        p["fieldConfig"]["overrides"] += list(overrides)
        p["options"] = {"legend": {"displayMode": legend, "placement": "bottom",
                                   "calcs": legend_calcs if legend_calcs is not None
                                   else ["lastNotNull", "max", "mean"]},
                        "tooltip": {"mode": "multi", "sort": "desc"}}
        return p

    def bars(self, title, items, at, unit="short", desc="", transforms=None,
             th=None, maxv=None, mode="gradient"):
        p = self.base("bargauge", title, items, at, desc, unit, transforms)
        d = p["fieldConfig"]["defaults"]
        d["thresholds"] = th or steps(BLUE)
        d["min"] = 0
        if maxv is not None:
            d["max"] = maxv
        p["options"] = {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "",
                                          "values": False},
                        "orientation": "horizontal", "displayMode": mode,
                        "showUnfilled": True, "minVizHeight": 10,
                        "minVizWidth": 0, "valueMode": "color"}
        return p

    def row(self, title, y):
        return {"id": self.nid(), "type": "row", "title": title,
                "collapsed": False, "gridPos": pos(0, y, 24, 1), "panels": []}

    def problems(self, y):
        t = self.t
        sev = [(0, "Not classified", "rgb(108, 108, 108)"),
               (1, "Information", "rgb(120, 158, 183)"),
               (2, "Warning", "rgb(175, 180, 36)"),
               (3, "Average", "rgb(255, 137, 30)"),
               (4, "High", "rgb(255, 101, 72)"),
               (5, "Disaster", "rgb(215, 0, 0)")]
        return {
            "id": self.nid(), "type": "alexanderzobnin-zabbix-triggers-panel",
            "title": t("Open problems"), "datasource": DS,
            "gridPos": pos(0, y, 24, 7),
            "targets": [{"datasource": DS, "refId": "A", "queryType": 5,
                         "group": {"filter": GROUP}, "host": {"filter": "$host"},
                         "application": {"filter": "/.*/"}, "item": {"filter": ""},
                         "trigger": {"filter": ""}, "tags": {"filter": ""},
                         "proxy": {"filter": ""}, "functions": [],
                         "showProblems": "problems", "resultFormat": "time_series",
                         "options": {"acknowledged": 2, "hostProxy": False,
                                     "hostsInMaintenance": False, "limit": 1001,
                                     "minSeverity": 0,
                                     "severities": [0, 1, 2, 3, 4, 5],
                                     "sortProblems": "default"}}],
            "layout": "table", "schemaVersion": 8, "fontSize": "110%",
            "pageSize": 5, "limit": 100, "sortProblems": "lastchange",
            "hostField": False, "hostTechNameField": False, "hostGroups": False,
            "hostProxy": False, "severityField": True, "statusField": False,
            "statusIcon": True, "ageField": True, "ackField": True,
            "descriptionField": True, "descriptionAtNewLine": False,
            "showTags": False, "highlightBackground": True,
            "highlightNewEvents": True, "highlightNewerThan": "1h",
            "markAckEvents": True, "problemTimeline": True,
            "customLastChangeFormat": False, "lastChangeFormat": "",
            "okEventColor": "rgb(56, 189, 113)",
            "ackEventColor": "rgb(56, 219, 156)",
            "triggerSeverity": [{"priority": p, "severity": t(n), "color": c,
                                 "show": True} for p, n, c in sev],
            "links": []}

    def panels(self, logo):
        t = self.t
        stat, ts, bars = self.stat, self.ts, self.bars
        P = []
        header = (
            '<div style="display:flex;align-items:center;height:100%;padding:0 6px">\n'
            f'<img src="data:image/png;base64,{logo}" alt="Prisma" style="height:64px">\n'
            '<div style="margin-left:22px;padding-left:20px;border-left:3px solid #33CC33">\n'
            '<div style="font-size:26px;font-weight:600;color:#FFFFFF;line-height:1.25">'
            'CGNAT &middot; $host</div>\n'
            '<div style="font-size:14px;color:#9FA7B3">Prisma Routing &mdash; '
            f'{t("collected by Zabbix over SNMP")}</div>\n'
            '</div></div>')
        P.append({"id": self.nid(), "type": "text", "title": "",
                  "transparent": True, "gridPos": pos(0, 0, 24, 4),
                  "options": {"mode": "html", "content": header}})
        y = 4

        # The six numbers an operator reads first, then the box's own health,
        # then what Zabbix says is wrong. No row header: the top of the page.
        P += [
            stat(t("Subscribers"), ["CGNAT: subscribers"], pos(0, y, 4, 4),
                 desc=t("Subscribers with at least one session on the CGNAT")),
            stat(t("Sessions"), ["CGNAT: sessions"], pos(4, y, 4, 4),
                 desc=t("Sessions (flows) translated now")),
            stat(t("Ports in use"), ["CGNAT: ports in use"], pos(8, y, 4, 4),
                 desc=t("Public ports the sessions use")),
            stat(t("Pool: blocks in use"), ["/Pool .*: block utilisation/"],
                 pos(12, y, 4, 4), unit="percent",
                 th=steps(GREEN, 80, YELLOW, 95, RED),
                 desc=t("Port blocks of the pool given to subscribers. "
                        "Warning at 80%, critical at 95%.")),
            stat(t("Subscribers at their limit"), ["CGNAT: subscribers near full"],
                 pos(16, y, 4, 4), th=steps(GREEN, 1, YELLOW, 50, ORANGE),
                 desc=t("Subscribers with nearly every port of their own block "
                        "in use: they are the ones the port refusals come from.")),
            stat(t("Port refusals"), ["CGNAT: port refusals per second"],
                 pos(20, y, 4, 4), unit="suffix:/s", decimals=0,
                 th=steps(GREEN, 1, YELLOW, 100, RED),
                 desc=t("New connections refused because the subscriber's "
                        "block has no free port.")),
        ]
        y += 4
        P += [
            stat(t("Boot self-test"), ["Self-test: verdict"], pos(0, y, 4, 3),
                 bg=True, graph=False,
                 maps=vmap([(1, "OK", GREEN), (2, t("OK with warnings"), YELLOW),
                            (3, t("Not forwarding"), RED), (4, t("FAILED"), RED)]),
                 desc=t("The verdict of the last boot's self-test. The detail "
                        "is on the box's console.")),
            stat(t("Configuration saved"),
                 ["Configuration: running differs from saved"],
                 pos(4, y, 4, 3), bg=True, graph=False,
                 maps=vmap([(1, t("Save pending"), YELLOW), (2, t("Saved"), GREEN)]),
                 desc=t("Whether a commit has not been written with save yet: "
                        "a reboot loses it.")),
            stat(t("Configuration trail"), ["Configuration trail: state"],
                 pos(8, y, 4, 3), bg=True, graph=False,
                 maps=vmap([(1, t("Intact"), GREEN), (2, t("Empty"), YELLOW),
                            (3, t("Broken"), RED), (4, t("Truncated"), RED),
                            (5, t("Incomplete"), YELLOW)])),
            stat("BGP", ["/^BGP peer .*: state$/"], pos(12, y, 6, 3), bg=True,
                 graph=False, names=True,
                 transforms=renames(("^BGP peer (.*): state$", "$1")),
                 maps=vmap([(1, "idle", RED), (2, "connect", RED),
                            (3, "active", RED), (4, "opensent", ORANGE),
                            (5, "openconfirm", ORANGE), (6, "UP", GREEN)]),
                 text={"titleSize": 15, "valueSize": 22},
                 desc=t("The state of each BGP session of the box")),
            stat("Uptime", ["Uptime", "Dataplane uptime"], pos(18, y, 6, 3),
                 unit="dtdhms", names=True, graph=False,
                 transforms=renames(("^Uptime$", "Box"),
                                    ("^Dataplane uptime$", "Dataplane")),
                 th=steps(RED, 600, YELLOW, 86400, GREEN),
                 text={"titleSize": 13, "valueSize": 18},
                 desc=t("How long the box and the dataplane have been up. A "
                        "dataplane younger than the box restarted on its own.")),
        ]
        y += 3
        P.append(self.problems(y))
        y += 7

        # Inbound up, outbound mirrored below the axis: on a CGNAT the two
        # directions of one subscriber's flow are on two VLANs, and side by
        # side they read as one.
        IN, OUT = t("In"), t("Out")
        mirror = [ovr(OUT, custom__transform="negative-Y",
                      color={"mode": "fixed", "fixedColor": C_OUT}),
                  ovr(IN, color={"mode": "fixed", "fixedColor": C_IN})]
        P.append(self.row(t("Traffic"), y))
        y += 1
        traffic = ts("Interface $interface",
                     ["/^Interface ${interface:regex}: bits (received|sent)$/"],
                     pos(0, y, 12, 9), unit="bps", overrides=mirror, fill=20,
                     transforms=renames((".*bits received$", IN),
                                        (".*bits sent$", OUT)),
                     desc=t("In upwards, out mirrored downwards. The name in "
                            "brackets is the port's description on the box."))
        traffic.update({"repeat": "interface", "repeatDirection": "h",
                        "maxPerRow": 2})
        P.append(traffic)
        y += 9
        # Packets fill a card or a worker before bits do (#778): an attack of
        # small ones is a quiet evening on the panel above.
        pkts = ts("Interface $interface: " + t("packets"),
                  ["/^Interface ${interface:regex}: packets (received|sent)$/"],
                  pos(0, y, 12, 8), unit="pps", overrides=mirror, fill=20,
                  transforms=renames((".*packets received$", IN),
                                     (".*packets sent$", OUT)),
                  desc=t("Packets per second, in upwards, out mirrored "
                         "downwards. Many packets and few bits is how a flood "
                         "of small ones looks."))
        pkts.update({"repeat": "interface", "repeatDirection": "h",
                     "maxPerRow": 2})
        P.append(pkts)
        y += 8
        P += [
            ts(t("Inbound discards"),
               ["/^Interface ${interface:regex}: inbound discards$/"],
               pos(0, y, 12, 8), unit="pps", decimals=0,
               legend_calcs=["lastNotNull", "max", "mean"],
               transforms=renames(("^Interface (.*): inbound discards$", "$1")),
               desc=t("Packets that arrived on the selected interfaces and "
                      "were discarded, per second.")),
            ts(t("Errors"),
               ["/^Interface ${interface:regex}: (inbound|outbound) errors$/"],
               pos(12, y, 12, 8), unit="pps", decimals=0,
               legend_calcs=["lastNotNull", "max"],
               transforms=renames(("^Interface (.*): inbound errors$",
                                   "$1 " + t("in")),
                                  ("^Interface (.*): outbound errors$",
                                   "$1 " + t("out"))),
               desc=t("Packets with an error on the selected interfaces, per "
                      "second.")),
        ]
        y += 8

        P.append(self.row("CGNAT", y))
        y += 1
        SES, SUB = t("Sessions"), t("Subscribers")
        REF, DROP = t("Port refusals"), t("Packets dropped")
        P += [
            ts(t("Sessions and subscribers"),
               ["CGNAT: sessions", "CGNAT: subscribers"], pos(0, y, 12, 8),
               transforms=renames(("^CGNAT: sessions$", SES),
                                  ("^CGNAT: subscribers$", SUB)),
               overrides=[ovr(SUB, custom__axisPlacement="right",
                              color={"mode": "fixed", "fixedColor": "#FF9830"}),
                          ovr(SES, color={"mode": "fixed", "fixedColor": C_OUT})]),
            ts(t("Port refusals and drops"),
               ["CGNAT: port refusals per second",
                "CGNAT: packets dropped per second"],
               pos(12, y, 12, 8), unit="suffix:/s", decimals=0,
               transforms=renames(("^CGNAT: port refusals per second$", REF),
                                  ("^CGNAT: packets dropped per second$", DROP)),
               overrides=[ovr(REF, color={"mode": "fixed", "fixedColor": "#F2495C"}),
                          ovr(DROP, color={"mode": "fixed", "fixedColor": "#FADE2A"})],
               desc=t("Refusals: a new connection with no free port in the "
                      "subscriber's block. Drops: packets the CGNAT did not "
                      "translate.")),
        ]
        y += 8
        # Worker 1 is the main thread: it holds no slice of the pool and
        # translates nothing, so it is left out rather than reading as an
        # unbalanced worker.
        W = "/^Worker ([2-9]|[1-9][0-9]+): {}$/"
        P += [
            bars(t("Sessions per worker"), [W.format("sessions")],
                 pos(0, y, 8, 9),
                 transforms=renames(("^Worker (.*): sessions$", "Worker $1")),
                 desc=t("How the sessions are spread over the dataplane's "
                        "workers. Bars alike mean the load is spread well.")),
            bars(t("Subscribers per worker"), [W.format("subscribers")],
                 pos(8, y, 8, 9),
                 transforms=renames(("^Worker (.*): subscribers$", "Worker $1"))),
            ts(t("Pool: blocks in use"), ["/Pool .*: block utilisation/"],
               pos(16, y, 8, 9), unit="percent", soft_max=100,
               th=steps(GREEN, 80, YELLOW, 95, RED), th_style="line+area",
               legend_calcs=["lastNotNull", "max"],
               transforms=renames(("^Pool (.*): block utilisation$", "Pool $1")),
               desc=t("The pool's blocks in use over time, with the warning "
                      "(80%) and critical (95%) bands.")),
        ]
        y += 9
        USED, HELD = t("In use by sessions"), t("Held in subscribers' blocks")
        P.append(
            ts(t("Ports"), ["CGNAT: ports in use", "CGNAT: ports in held blocks"],
               pos(0, y, 24, 7), legend_calcs=["lastNotNull", "max"],
               transforms=renames(("^CGNAT: ports in use$", USED),
                                  ("^CGNAT: ports in held blocks$", HELD)),
               overrides=[ovr(HELD, custom__axisPlacement="right",
                              color={"mode": "fixed", "fixedColor": "#B877D9"}),
                          ovr(USED, color={"mode": "fixed", "fixedColor": C_IN})],
               desc=t("Held ports are those of the blocks given to "
                      "subscribers; in use are those with a session now.")))
        y += 7

        P.append(self.row(t("Routing"), y))
        y += 1
        P += [
            stat(t("BGP: established for"), ["/^BGP peer .*: established for$/"],
                 pos(0, y, 8, 6), unit="dtdhms", names=True, graph=False,
                 th=steps(RED, 600, YELLOW, 3600, GREEN), orientation="horizontal",
                 transforms=renames(("^BGP peer (.*): established for$", "$1"))),
            ts(t("BGP: updates per second"),
               ["/^BGP peer .*: updates (received|sent) per second$/"],
               pos(8, y, 12, 6), unit="suffix:/s", legend_calcs=[], legend="list",
               transforms=renames(
                   ("^BGP peer (.*): updates received per second$",
                    "$1 " + t("received")),
                   ("^BGP peer (.*): updates sent per second$",
                    "$1 " + t("sent")))),
            stat(t("Routes in the FIB"), ["FIB: routes (IPv4 and IPv6)"],
                 pos(20, y, 4, 6),
                 desc=t("IPv4 and IPv6 routes installed in the dataplane")),
        ]
        y += 6

        # HOST-RESOURCES-MIB numbers the processors from 196608 (hrDeviceIndex
        # of the first one, as net-snmp serves it).
        cores = [("^CPU {}: utilisation$".format(196608 + i), f"{t('Core')} {i}")
                 for i in range(64)]
        P.append(self.row(t("System"), y))
        y += 1
        P += [
            bars(t("CPU per core"), ["/^CPU .*: utilisation$/"], pos(0, y, 8, 9),
                 unit="percent", maxv=100, mode="basic", th=steps(BLUE),
                 transforms=renames(*cores),
                 desc=t("The workers' cores are at 100% by design: DPDK polls "
                        "the cards without pause. Only the control core (the "
                        "first) says anything about the box's load.")),
            ts("Load average", ["Load average (1m)"], pos(8, y, 8, 9),
               legend_calcs=["lastNotNull", "max"], decimals=1,
               transforms=renames(("^Load average \\(1m\\)$", "Load 1m")),
               desc=t("It counts the workers' threads, always busy: a value "
                      "near the number of workers is normal.")),
            stat(t("Memory available"), ["Memory: available"], pos(16, y, 8, 5),
                 unit="bytes", decimals=1,
                 th=steps(RED, 512 * 2**20, YELLOW, 2 * 2**30, GREEN),
                 desc=t("Memory the system can still give. Warning below "
                        "2 GiB, critical below 512 MiB.")),
            bars(t("Disk used"), ["/: space used$/"], pos(16, y + 5, 8, 4),
                 unit="percent", maxv=100, th=steps(GREEN, 80, YELLOW, 90, RED),
                 transforms=renames(("^(.*): space used$", "$1"))),
            # A processor's "received" is the other's "sent", so one line each
            # way says it all (#771).
            ts(t("Between the processors (QPI/UPI)"),
               ["/^Processor .*: sent to the other processor$/"],
               pos(0, y + 9, 24, 8), unit="bps", decimals=1,
               transforms=renames(("^Processor 1: .*$", "0 → 1"),
                                  ("^Processor 2: .*$", "1 → 0")),
               desc=t("What each processor sends the other for memory. High "
                      "with a card on one and its worker or memory on the "
                      "other. No data: one processor, or counters the box "
                      "does not expose.")),
        ]
        return P


def qvar(name, label, q, current=None, regex="", multi=False):
    full = {"application": "", "itemTag": "", "item": "", "host": "",
            "group": ""}
    full.update(q)
    return {"name": name, "label": label, "type": "query", "datasource": DS,
            "query": full, "definition": "", "refresh": 2, "sort": 1,
            "regex": regex, "hide": 0, "multi": multi, "includeAll": multi,
            "current": current or {}, "options": []}


def dashboard(t, logo, current):
    """The dashboard, labelled by `t`, opening on the selection `current`."""
    return {
        "uid": "prisma-routing", "title": "Prisma Routing",
        "tags": ["prisma", "cgnat"], "timezone": "browser", "refresh": "1m",
        "schemaVersion": 37, "version": 1, "graphTooltip": 1, "liveNow": False,
        "editable": True, "time": {"from": "now-3h", "to": "now"},
        "description": t("CGNAT, traffic, routing and health of Prisma Routing, "
                         "over the template Prisma Routing by SNMP"),
        "links": [],
        "templating": {"list": [
            {"name": "datasource", "label": "Zabbix", "type": "datasource",
             "query": ZBX, "refresh": 1, "hide": 0, "regex": "",
             "includeAll": False, "multi": False, "options": [],
             "current": current.get("datasource", {})},
            qvar("group", t("Group"), {"queryType": "group", "group": "/.*/"},
                 current.get("group")),
            qvar("host", "Host", {"queryType": "host", "group": "$group",
                                  "host": "/.*/"}, current.get("host")),
            # Whatever {#IFNAME}({#IFALIAS}) the box serves.
            qvar("interface", "Interface",
                 {"queryType": "item", "group": "$group", "host": "$host",
                  "item": "/^Interface .*: bits received$/"},
                 current.get("interface", {"text": "All", "value": "$__all"}),
                 regex="/^Interface (.*): bits received$/", multi=True),
        ]},
        "panels": Builder(t).panels(logo),
    }


#: What the import screen checks before it offers to import.
REQUIRES = [
    {"type": "grafana", "id": "grafana", "name": "Grafana", "version": "9.3.0"},
    {"type": "datasource", "id": ZBX, "name": "Zabbix", "version": "4.2.0"},
    {"type": "panel", "id": "alexanderzobnin-zabbix-triggers-panel",
     "name": "Zabbix Problems", "version": "4.2.0"},
    {"type": "panel", "id": "stat", "name": "Stat", "version": ""},
    {"type": "panel", "id": "timeseries", "name": "Time series", "version": ""},
    {"type": "panel", "id": "bargauge", "name": "Bar gauge", "version": ""},
    {"type": "panel", "id": "text", "name": "Text", "version": ""},
]


def wrapped(dash, api=None):
    """`dash` for the import screen, or for POST /api/dashboards/db."""
    if api is not None:
        return {"dashboard": dash, "overwrite": True, "folderId": 0,
                "message": api}
    return {"__inputs": [], "__requires": REQUIRES, **dash}


# not a unit: the command line; test/test_monitoring_files.py runs it and
# compares what it prints with the shipped files.
def main(argv):
    lang, api, current = "en", None, {}
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--lang" and args and args[0] in ("en", "pt-BR"):
            lang = args.pop(0)
        elif a == "--api" and args:
            api = args.pop(0)
        elif a == "--current" and args:
            current = json.loads(args.pop(0))
        else:
            sys.exit("usage: grafana-dashboard.py [--lang en|pt-BR] "
                     "[--api <message>] [--current <json>]")
    table = None
    if lang != "en":
        with open(os.path.join(HERE, f"labels.{lang}.json")) as f:
            table = json.load(f)
    t = Labels(table)
    with open(os.path.join(HERE, "prisma-logo.png"), "rb") as f:
        logo = base64.b64encode(f.read()).decode()
    out = wrapped(dashboard(t, logo, current), api)
    if t.missing or t.unused():
        sys.exit(f"labels.{lang}.json: no translation for {t.missing}; "
                 f"translations no label uses: {t.unused()}")
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main(sys.argv[1:])
