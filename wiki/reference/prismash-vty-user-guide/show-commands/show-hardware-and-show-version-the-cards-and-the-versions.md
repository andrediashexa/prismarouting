# show hardware and show version: the cards and the versions

The network cards the box has, and the versions of what is installed and running. This page is part of [show commands](/s/wiki/doc/show-commands-3WvebaLZkm).

## `show hardware` — the network cards the box has

`show interface` answers from the **dataplane**. On a freshly installed box the dataplane has received no card at all, so that screen comes up empty — precisely at the moment you need to see which cards exist to choose one. `show hardware` answers the other question: **which physical cards Linux sees on this box**, with what is enough to decide.

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   ixgbe            down           -
    b4:96:91:0d:1e:2f  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
```

Above the list comes a line about what the dataplane already has; below it, the card count and **what the box is going to do with each one** — both parts are described further below.

| Column | What it is |
|--------|------------|
| `Interface` | the name Linux gives the card |
| `PCI`  | the PCI address, which is how the dataplane claims the device |
| `Driver` | the driver that has the card **now** |
| `Link` | the link, as the kernel reports it |
| `Speed` | the speed, when the kernel reports it; `-` when the link is down and there is no speed to report |

The `Link` column is wide because the values the kernel writes there are not just `up` and `down`: when the state cannot be read it becomes `unknown`, and there are `lowerlayerdown`, `notpresent`, `dormant` and `testing`. For a while the column was exactly as wide as `up`, and with a longer state the state and the speed came out stuck together - `unknown-`, `unknown1000Mb/s` -, which is a screen the operator misreads without realizing it.

Below each card come the **MAC**, whole on a single line — it is what you compare with the port label or with the DHCP reservation —, the driver that has it, and what happens to that driver when the card is handed to the dataplane.

That last line matters more than it seems. Every freshly installed box has all its cards on a kernel driver: saying only *"DPDK does not take a card through this driver"* is true and reads as *"this card is no good"* — even more so in a single-card VM, where it is the only thing said about the only card. Saying **which driver the box moves the card to** turns a dead end into a step. The driver name there is not a guess: it is the same one the box will actually use, asked of whoever decides, and on a box without IOMMU it comes out `uio_pci_generic` instead of `vfio-pci`.

### The `*** carries the DEFAULT ROUTE ***` mark

It is the most important half of the screen. The card that carries the default route is how this box is reached, and it is the question to ask before deciding anything about cards.

The box does not wait for someone to name the dataplane card: it claims **every card it has, except one reserved for Linux** — the management network one recorded at installation — **and never the last one**. Below the list the screen says this about this box, with the names, and says what happens to the default route card if the dataplane takes it:

```
  2 NIC(s) on this box, as Linux has them
  The dataplane claims 1 of this box's 2 cards. It claims every card this box
  has except one reserved for Linux, and never the last one.
  Claimed by the dataplane:
    ens1f0
  Reserved for Linux:
    eno1
  It is the management network this box was installed with.
  'interface <name>' under 'system', 'dataplane' claims that card alone
  instead.
  'eno1' carries the default route: it is how this box is reached. If the
  dataplane takes it, named or claimed, its address moves onto the linux_cp
  pair the dataplane keeps for it, and this box is then reached through the
  dataplane rather than beside it.
```

The count is of the **box's** cards, not of the list above. A card the dataplane has already taken disappears from Linux, so on a box with one management card and two data cards already handed over the list shows only the management one — and the screen, up to 0.153.3, counted that list as the whole box: it said the management card was *"the only card this box has"*, that the dataplane would take it and that this would happen at the next boot. It did not happen; the reservation held. Now the screen adds to the Linux cards those the tuning claimed at this boot (the `dev` blocks of `/etc/vpp/startup.conf`) and says `claims 2 of this box's 3 cards`, with the two under `Claimed by the dataplane:` and the management one under `Reserved for Linux:`.

`interface <card>` under `system` > `dataplane` is an **explicit choice**: the box starts claiming that card and no other, and the screen says so in place of the rule. `no interface`, at the same level, hands the choice back to the box.

When the default route is on a card that is **not** the one reserved at installation, the screen warns that the box will claim it at the next dataplane start — this is where you find out that the reservation was not made.

On a box that has **only that** card, it goes to the dataplane anyway, because the reservation never keeps the last one, and the management address goes along to the pair the dataplane maintains: the box becomes reachable **through** the dataplane. The card keeps its MAC, so nothing outside needs to learn a new address. The screen says this and closes with:

```
  Nothing is armed and nothing has to be confirmed.
```

There is no `commit confirmed` or restart to confirm in this handover. The step by step is in [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).

On a box with no default route at all, the screen says so instead of simply marking nothing:

```
  no interface carries a default route on this box, so none of them is the
  management path by that test.
```

And when the default route is on something this list does not hold — a bridge, a *bond*, a VLAN, a card without a PCI address —, the box **names** that thing, instead of letting the absence of the mark speak:

```
  none of these carries the default route. It is on 'br0', which is not a PCI
  NIC, and that is still the path this box is reached over.
```

A list with no mark at all would be read as *"none of these is the management path"*, and that is exactly the reading that costs you the box.

A card that Linux sees and the dataplane does **not yet** have — a card installed with the box powered on, for example — is named below the list: the box says the dataplane does not have it yet and that `system reboot` solves it, saying first what the restart costs.

### The driver verdict, and what the box does with it

The dataplane cannot take a card that is bound to a kernel driver. There are three verdicts, and two of them come with the second line that says what the box will do:

| Verdict | What it means | Second line |
|---------|---------------|-------------|
| `<driver>, a kernel driver` | the card is on the kernel driver (`ixgbe`, `i40e`, `virtio-pci`, …) | `DPDK cannot take the card through it as it is; when this card is given to the dataplane the box moves it to <DPDK driver>` |
| `<driver> is a driver DPDK can use` | the card is already prepared for the dataplane — `vfio-pci`, `uio_pci_generic` or `igb_uio` | none: there is nothing to move |
| `no driver is bound to it at all` | no driver has the device | `DPDK needs a driver bound to the card; when this card is given to the dataplane the box moves it to <DPDK driver>` |

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   vfio-pci         up             10000Mb/s
    b4:96:91:0d:1e:2f  vfio-pci is a driver DPDK can use
  ens1f1        0000:5e:00.1   (none)           down           -
    b4:96:91:0d:1e:30  no driver is bound to it at all
      DPDK needs a driver bound to the card; when this card is given to the
      dataplane the box moves it to vfio-pci
```

The DPDK driver name on the second line **is this box's**, and not a generic name: on a box with IOMMU on it comes out `vfio-pci`, and on one without IOMMU it comes out `uio_pci_generic`. The screen does not recompute this choice — it asks whoever actually makes it at the time of handing over the card, so that a screen cannot promise one driver and the handover use another.

A card with no driver at all shows `(none)` in the `Driver` column. It is a normal state and not a defect: it happens with a card that was with the dataplane and was given back, and with one the kernel could not claim.

Mellanox's `mlx5` is the exception: it is a bifurcated driver and the dataplane works with it without changing drivers.

### The first line says what the dataplane already has

Always, and before the list. A card the **dataplane has already taken** disappears from the Linux listing — it is no longer there to be listed. Without this line, a card handed to the dataplane and a card that never existed in the box would look the same, and one of those two is a hardware fault.

```
prisma> show hardware
  the dataplane holds enp2s0. A NIC VPP owns is no longer listed by Linux, so
  it is not in the list below.
```

When the dataplane has no interface at all, the line is the **same diagnosis** that `show interface` and the boot self-test give, read from the same sources: two diagnoses of the same fact that disagree with each other are worse than one.

And a box where Linux sees no PCI card at all gets a sentence, not an empty table. The sentence separates the three cases, which look the same in a table: the dataplane already has all the cards (the line above says which), the dataplane could not be queried (and then the sentence says where this box writes why the dataplane is silent: on an installed box, `systemctl status prisma-routing-containers` and the dataplane container's log), or there is no card anywhere. A virtio card in a virtual machine has a PCI address and works: if it does not appear here, it is not in Linux either.

*"There is nothing to show"* and *"there is nothing wrong"* look the same on a screen, and this screen is read on a box that is forwarding nothing.

## `show version` — the box's versions and which daemons are up

When a `show bgp`, a `show ospf` or a `show isis` does not answer, and when a `commit` refuses a routing instance, the box sends you here. This screen answers: it names the running and the stopped daemons, one by one.

```
prisma> show version
Prisma Routing 0.67.0 (a1b2c3d)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
  api:       one connection (vpp_papi)
  routing:   FRRouting 10.7.1
  daemons:   running  bgpd mgmtd ospfd staticd zebra
             stopped  isisd ospf6d
             a stopped daemon takes the configuration that needs it and reaches
             nothing; enable it in /etc/frr/daemons and restart frr
```

The `api:` line says how this session talks to the dataplane: `one connection (vpp_papi)` is the normal case; `vat2, a process per message` works, is much slower per message, and comes with the reason below it. After the daemons comes the `uptime:` line, with how long the box and the dataplane have been up.

The daemons line says what to do: a stopped daemon receives the configuration that depends on it and goes nowhere. Enable it in `/etc/frr/daemons` and restart `frr`. If the one stopped is one of those FRR itself brings up on its own, the message is different — in that case FRR has not finished coming up, and editing `/etc/frr/daemons` changes nothing.

The stopped ones appear **by name**, and not as absence from the list of running ones. Whoever gets here came from a message that cited **one** daemon, and searching for a word that is not there is exactly how the wrong conclusion is drawn.

If FRR does not answer, the screen says so, and not "no daemon running":

```
  daemons:   FRR is not answering, so which daemons are running is not known
             this box's routing control plane is down rather than idle:
             'systemctl status frr' and its journal say why
```

These are different failures with different fixes: an FRR that does not answer is the control plane down, and the fix is to bring FRR up; an FRR that answers with nothing up is a box whose daemons were never enabled, and the fix is in `/etc/frr/daemons`. Reading the first as the second sends the operator to edit a file on a box that would not have read it.

### Which build is actually forwarding

The `plugin:` line is the version of the **dataplane that is loaded now**, read from the box itself. The first line, `Prisma Routing`, is the version of what is installed on disk. The vast majority of the time the two are the same and the box says nothing more about it.

They drift apart at a predictable moment: **between an upgrade and the next boot**. Upgrading replaces the dataplane on disk and **does not restart** the running dataplane — on purpose, because restarting it drops every session on the box. Until the reboot, therefore, the VTY, the self-test and the collector are already the new version and what translates packets is still the old one. The screen then says so:

```
prisma> show version
Prisma Routing 0.68.0 (9f8e7d6)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
             this is the build the dataplane was loaded with at the last boot,
             and it is not the Prisma Routing build above. An upgrade replaces
             bpa_plugin.so on disk and does not restart the dataplane, so until
             this box is rebooted, or 'system dataplane restart' is run, it
             goes on translating with the old one - and both of those end every
             session it is carrying.
```

It is not a defect, it is a state — and it is a state that **you choose when to end**. Restarting the dataplane, by reboot or by the command the message itself cites, loads the new version and drops all translated sessions at the moment the command is given. That is why the box informs and does not act on its own: this is a maintenance window, not a routine task.

The suffix in parentheses identifies the tree that build came from. If it ends in `-dirty`, that build is **not** a published version: it came from a tree with uncommitted changes, and that needs to show up before any investigation starts down the wrong path.

If the dataplane does not answer, the line says so — and not "no plugin":

```
  plugin:    the dataplane is not answering, so its build is not known
             this box is not forwarding at all rather than forwarding with an
             old build: 'systemctl status vpp' and its journal say why the
             dataplane is silent
```

And if it answers while up **without the CGNAT plugin loaded**, the message is different, because the fix is different: then the box forwards and translates nothing.

### What this screen does not check

The comparison above is between **two** files: the one on disk and the one the dataplane loaded. The `Prisma Routing` line is a statement about some thirty, and the other twenty-eight are not checked here, on purpose: `show version` is run all the time while working, and redoing the calculation each time would be expensive just to say everything is fine.

What checks all of them is the **boot self-test**, once per boot, against the list the installation left on the box. If any file is not from the version the box reports, that is where it shows up, with the file name. The **Operation and diagnostics** page describes that line and what to do with it.

# See also

* [show commands](/s/wiki/doc/show-commands-3WvebaLZkm) — the page that brings this subject together
