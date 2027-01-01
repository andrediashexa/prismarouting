# How many are near the limit: the histogram and the alarm

`show cgnat top` answers **who** is near the limit. This page shows how to find out **how many** are, and how to turn on an alarm that warns on its own before the customer loses traffic.


:::info
**In short:** `show cgnat pool` shows how many subscribers are in each usage band of their own block. `utilisation-alarm <threshold>` writes one line to the log when a subscriber crosses the threshold, once per crossing.

:::

# The histogram: the shape of usage

The question "how many?" decides whether you have an infected customer or a badly sized pool.

```
show cgnat pool
```

Along with the pool capacity, it prints the distribution of how much each subscriber is using of their own block:

```
utilisation  2 subscriber(s) holding a block
   75-89%  1
      100%  1
alarm at     75% of a subscriber's block
```

The **shape** matters more than the average. With 200 thousand subscribers, a pool can look half empty while a thousand customers are pinned at the limit. The average does not show that. What settles it is seeing how many are near the end of the block, and whether that number is growing.


:::info
The histogram is computed at the moment you run the command, by walking the port maps the allocator already keeps. Nothing is counted per packet and the session table is not touched: running it on a loaded box costs no traffic.

:::

# The alarm: a warning before exhaustion

The alarm ships **off**. To turn it on, per pool:


1. Set the threshold (from 1 to 100, in % of the subscriber's block):

   ```
   configure
    nat
     cgnat
      pool residencial
       utilisation-alarm 75
       exit
      exit
     exit
    commit
   ```
2. Done: it is a setting **applied in place**. Turning it on, changing it or turning it off drops no one. To turn it off, use `no utilisation-alarm`.

When a subscriber crosses the threshold, **one** line goes to the dataplane log (the dataplane is the part that forwards packets), at warning level. It says who the subscriber is, how much they are using and what the line is ahead of:

```
subscriber 5 of pool residencial is 75% through its 512 ports on 200.150.10.7:
past the 75% alarm. RFC 8158 natEvent 12 would only report this once the
customer had already started losing traffic.
```

The last sentence is why the alarm exists. `natEvent 12` reports exhaustion, that is, the moment the customer **started losing traffic**, when the support call is already in the queue. The alarm reports the path to it.

## Once per crossing

The alarm speaks **once per crossing**, not once per allocation. After the line, the subscriber can keep filling up and nothing more is said.


:::info
This is design, not thrift. One line per allocation above the threshold would make a log nobody can keep, and the subscriber who triggers the alarm is precisely the one allocating fastest. **Ten points of hysteresis** clear the mark: the mark is only cleared when usage drops 10 points below the threshold. That way, a subscriber sitting exactly on the threshold does not generate a line every time a port is released and taken again.

:::

The alarm is evaluated **only where a port is taken**, because that is the only place usage goes up. The practical consequence: a subscriber who emptied the block and never allocated anything again keeps the mark raised. It is not a wrong answer, it is stale state: the alarm speaks about a subscriber **filling up**, and someone who stopped asking for ports is not filling up.

# How to know it worked

Run `show cgnat pool`. The last line of the histogram should show the threshold you set, for example `alarm at     75% of a subscriber's block`.

# See also

* [When a subscriber's block fills up](/s/wiki-en/doc/when-a-subscribers-block-fills-up-NvSSgpWda1) — the overview and the diagnosis of one subscriber
* [Extended blocks and the reserve](/s/wiki-en/doc/extended-blocks-and-the-reserve-x0x3HztwER)
