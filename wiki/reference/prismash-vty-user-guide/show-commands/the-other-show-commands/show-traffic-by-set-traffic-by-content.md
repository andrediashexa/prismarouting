# show traffic by-set: traffic by content

This page shows how to see how much of the traffic belongs to each content (YouTube, Netflix and others). Use it to plan cache, peering or transit.


:::info
**In short:** the API client defines the sets of prefixes (`SetPrefixSets`). The box adds up the download and upload bytes of each set, on the CGNAT interfaces, before translation. What is in no set shows as `other`, and the shares add up to 100%.

:::

# Example

```
prisma> show traffic by-set
traffic by set (CGNAT interfaces, counted before translation)
  set                      prefixes        down   share          up   share
  YouTube                      3200      3.0 TB   71.4%      1.0 GB    8.7%
  Netflix                      2100      1.0 TB   23.8%    500.0 MB    4.3%
  other                                200.0 GB    4.8%     10.0 GB   87.0%
  down = the packet's source is in the set, up = its destination is;
  bytes from the IP header on, since the sets were loaded
```

# How to read it

| Column | What it means |
|--------|---------------|
| `set`  | The name of the set; `other` is what is in no set |
| `prefixes` | How many prefixes the set has |
| `down` | Download bytes: the packet's **source** is in the set |
| `up`   | Upload bytes: the packet's **destination** is in the set |
| `share` | That set's share of the total in each direction |

The bytes count from the IP header on, since the sets were loaded.

# How the box counts

* Each set has a name and its IPv4 and IPv6 prefixes.
* For each packet that crosses the interfaces the CGNAT runs on, the box checks which set the address **at the other end** is in: the source for what arrives (download), the destination for what leaves (upload). Then it adds the bytes.
* The count happens before the CGNAT rewrites an address.
* Where two sets overlap, the longest prefix wins.

# What is kept

* The box **keeps the last push it accepted** and loads it again by itself after a dataplane restart or a reboot, and records an event (`prefix sets restored ...`).
* An empty `SetPrefixSets` turns counting off and deletes what was kept.
* The counters only grow from the moment the sets were loaded. The rates and the windows (1 h, 24 h, 7 days) are up to whoever reads them.
* The box does **not** keep anything per subscriber, nor any flow record.
* The sets live in the dataplane's memory: a dataplane restart loses them, and whoever sent them must send them again.
* With no set loaded, the box says `no prefix sets loaded`, and no packet goes through this work.

# See also

* [The other show commands](/s/wiki-en/doc/the-other-show-commands-YB5CK9t6oP) — the guide to these pages
