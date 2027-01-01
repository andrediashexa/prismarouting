# Does not forward: reading the boot self-test

The first place to look is the **boot self-test**: a report the box prints to the console on every boot, saying what it checked. This page translates the lines that answer "why doesn't it forward".

# Where to see it

The console is the serial port, IPMI or the virtual machine screen. The block starts with:

```
=============== Prisma Routing: boot self-test ==============
```

Each line is `[ ok ]`, `[warn]`, `[FAIL]` or `[info]`. Failures carry the reason on the lines below.

Some terms that show up:

* **Hugepages** are large memory pages reserved for the dataplane: the processor works less to find each packet.
* **DPDK** is the library that lets the dataplane talk straight to the network card, without going through Linux.
* **Workers** are the CPU cores dedicated to forwarding packets.

# Symptom, meaning and what to do

| The console says | What it means | What to do |
|------------------|---------------|------------|
| `[warn] running in FIRST BOOT mode: no pinning and no hugepages.` | first boot after installation: the CPU and memory tuning only takes effect from the next boot. Until then, the dataplane comes up conservatively, without DPDK | restart the box. This is expected, not a defect |
| `[warn] running between two tuning plans until the next reboot:` | a tuning change asked for more workers than the kernel isolated on this boot. The box forwards with the workers already isolated; the two lines below say how many now and how many later | restart when you can, to move to the new plan. Until then it forwards, with fewer cores |
| `[info] DPDK is off until hugepages exist; no NIC can be claimed yet` | the same case as the first boot, seen from the card side | restart    |
| `[warn] no dataplane interface: this box has no PCI network card for the` … | the box has no card the dataplane can take | see [show hardware](/s/wiki-en/doc/does-not-forward-show-interface-and-show-hardware-AwmQL3Qt3P). A virtio card in a virtual machine counts; a card Linux does not see does not |
| `[warn] no dataplane interface: this box has <n> card(s) and claimed` … | the box has cards and took none. The only candidate was the card through which it is reached, and it could not read its address, MAC and gateway to hand back to Linux | see [show hardware](/s/wiki-en/doc/does-not-forward-show-interface-and-show-hardware-AwmQL3Qt3P) and [name the card](/s/wiki-en/doc/does-not-forward-naming-the-card-and-restarting-the-dataplane-5zrU0liQvq) |
| `[FAIL] the dataplane has no interface, and one is named` | a card was handed to the dataplane and it does not have it; the lines below say which driver it is bound to | see [the causes](/s/wiki-en/doc/does-not-forward-the-causes-and-the-fix-cXfdbDpcFa) |
| `[FAIL] the dataplane holds interface(s) its driver refused to start:` | the dataplane has the port, but the card's driver refused to start it; everything else looks right | see [the causes](/s/wiki-en/doc/does-not-forward-the-causes-and-the-fix-cXfdbDpcFa) |
| `[FAIL] rx queues: none opened on <card>` | the same, seen through the queues: no receive queue was opened | see [the causes](/s/wiki-en/doc/does-not-forward-the-causes-and-the-fix-cXfdbDpcFa) |
| `[warn] rx queues: <n> of <m> on <card>, <k> requested` | the box forwards, but the card opened fewer queues than the tuning asked for: only `<n>` workers receive from it | nothing urgent: it does not prevent forwarding; it is capacity, not a defect |
| `[warn] requested and NOT in effect: <rule>` | a tuning rule (hugepages, `isolcpus` and others) was requested and the kernel did not apply it; the line below says what to do | see [the causes](/s/wiki-en/doc/does-not-forward-the-causes-and-the-fix-cXfdbDpcFa), *hugepages* |
| `[FAIL] VPP not responding` | the dataplane is not responding; the screen shows the last lines it wrote | see [the dataplane gave up](/s/wiki-en/doc/does-not-forward-the-dataplane-gave-up-JpjYwsJWIa) |
| `[FAIL] ... has restarted <n> times: it is looping` | the dataplane comes up and goes down in a loop | see [the dataplane gave up](/s/wiki-en/doc/does-not-forward-the-dataplane-gave-up-JpjYwsJWIa) |
| `[warn] a card this box has is not on the dataplane` | a card installed after boot was not taken | `system reboot` hands the card over; see [show hardware](/s/wiki-en/doc/does-not-forward-show-interface-and-show-hardware-AwmQL3Qt3P) |

# What it looks like on a box that forwards

The card line is `[ ok ]` and says which card the dataplane took and why:

* `claimed by this box with nobody asked`, when the box chose on its own;
* the configured name, when someone named one.

# Next step

[Does not forward: show interface and show hardware](/s/wiki-en/doc/does-not-forward-show-interface-and-show-hardware-AwmQL3Qt3P)
