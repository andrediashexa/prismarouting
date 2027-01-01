# Public addresses, log volume and the counters segment

This page brings together three sizing calculations: how many public addresses your subscriber count needs, how much log that produces, and the counters segment, which brings down the dataplane when it fills up. It is part of [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom).


:::info
**In short:**

* **Public addresses:** in deterministic mode, `subscribers × block-size ÷ 64512`. In dynamic mode, size by the guaranteed floor that `show cgnat pool` shows.
* **Log:** in dynamic mode, \~80 MB per day for 200 thousand subscribers. In deterministic mode, zero.
* **Counters segment:** the box sizes it by itself. It only matters if you create one interface per customer.

:::

# Roadmap

| Page | What it answers |
|------|-----------------|
| [How many public addresses](/s/wiki-en/doc/how-many-public-addresses-zQXwfJEhy7) | The deterministic math, and why dynamic mode has a ceiling and a guaranteed floor |
| [Log volume and the records partition](/s/wiki-en/doc/log-volume-and-the-records-partition-QQhSkoFkKs) | How much log each mode produces, and why the records have their own filesystem |
| [The counters segment](/s/wiki-en/doc/the-counters-segment-dV5KCYzGx1) | What it is, when it fills up and how to choose its size |

# See also

* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom): the page that brings this subject together
* [How much machine and how many IPs do I need?](/s/wiki-en/doc/how-much-machine-and-how-many-ips-do-i-need-mrhkywJ3gv): the quick math
