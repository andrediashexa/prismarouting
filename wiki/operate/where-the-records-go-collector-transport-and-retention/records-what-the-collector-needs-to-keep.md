# Records: what the collector needs to keep

Keeping the lines is not enough. For a record to answer a court order eleven months from now, the collector also needs to keep what gives them meaning. This page lists what.

# The list

| What | Why |
|------|-----|
| **The IPFIX template** of each exporter | without it the records are bytes |
| **The restart marker**, `systemInitTimeMilliseconds` (IE 160) | it is what distinguishes a box that went down from one that is still holding the block |
| **The enterprise number** of each syslog exporter | it is how the collector recognizes whose format it is |
| **The subscriber identity** | it ties the block to a person |
| **The instant of each record, in UTC** | it lets you put IPFIX and syslog side by side |

# The IPFIX template

The **template** is the "mold" that says how to read the bytes of each IPFIX record. The box sends the template at the start of each TCP connection and repeats it every minute. The block record over TCP uses template **258**. A collector with 256 from an old version cached simply waits for the new one.

# The restart marker

Keep the last value per exporter and observation domain.

* While the value does not change, an allocation without a release is still in effect.
* When it changes, every allocation open from before ended at that restart.

In syslog it arrives as the `BOOT-MARKER` line. Over UDP, the box resends it every 30 seconds. Over TCP and syslog, it goes once per boot, at the start of the stream, and once more right after a spill whose ceiling discarded records has been delivered.

# The enterprise number

Each syslog line carries the structured data as `cgnat@<number>`. The number is yours, there is no default, and the box refuses `logging syslog` without it.

# The subscriber identity

It goes in `subscriberId` in syslog and in element 371 `userName` in IPFIX over TCP. It always comes, with the name from the identity table or `unknown`. UDP does not carry it.


:::warning
**The identity is personal data.** It is the reason the log needs protection.

:::

# The instant

It is the instant of the event, in UTC, with millisecond precision, the same in both formats.

# Keep the allocation and the release

The release repeats the identity the allocation stated, so either of a block's two records answers on its own. Even so, keep both: the release is what closes the interval. Without it, the question *"who held this port at 2 p.m.?"* has two answers.

# Next step

[Records: when the collector disappears](/s/wiki-en/doc/records-when-the-collector-disappears-dNMPmK0TRO)
