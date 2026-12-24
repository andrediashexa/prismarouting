# Services and boot order

The box's services, the order they come up in, and how to see each one. This page is part of [Operations and troubleshooting](/s/wiki/doc/operations-and-troubleshooting-kql3GmIqmX).

# Services and boot order

**Since 0.117.0 the dataplane and routing run in containers.** The installed box enables `prisma-routing-containers.service` and disables `vpp.service` and `frr.service` — the three cannot run together, because they compete for the same sockets, the same hugepages and the same card.

```mermaid
flowchart LR
    T["prisma-routing-tune<br/><i>isolcpus, hugepages, card bind</i>"] -->|Before| C["prisma-routing-containers<br/><i>vpp + frr in containers</i>"]
    C --> H["prisma-routing.service<br/><i>applies the saved config</i>"]
    H --> S["prisma-routing-selftest<br/><i>report on the console</i>"]
    W["card-watch.timer<br/><i>every 5s</i>"] -.->|if the dataplane gives up| C
```

| Service | Function |
|---------|----------|
| `prisma-routing-tune` | boot tuning (isolcpus, hugepages); runs at **every** boot, with no sentinel, and again at each `system dataplane restart` |
| `prisma-routing-containers` | brings up the dataplane, routing, the management plane (the VTY), the CGNAT records exporter and, with PPPoE configured, the PPPoE control plane as containers |
| `prisma-routing-doors` | runs on the host what the VTY asks for (accounts, sshd, SNMP, reboot), only in the shapes it knows; each request becomes a line in the journal. Changes are root's; upgrade, reboot, shutdown and dataplane restart also belong to whoever has `operator`; questions that only read, to any account |
| `prisma-routing-card-watch.timer` | every 5 seconds: puts the configuration back on a dataplane Docker started again after a crash, and notices a dataplane that Docker gave up restarting, records the reason and gives the card back to the kernel |
| `prisma-routing-backplane` | the containers' own internal network, in a separate VRF, which does not leak into the main table |
| `prisma-routing.service` | applies the saved configuration (`prismash --load`) |
| `prisma-routing-selftest` | checks and reports on the console |

**The VTY runs in the management container** (`prisma-routing_mgmt_1`). Login lands in it with the user's own user and groups, so each account's role is the same as before. The container has only its own internal network, which reaches the host and nothing beyond it, and reads from the host, read-only, what the VTY needs to know about the box: the cards, the routes, the cores, whether the box is on the installation medium. What acts on the host goes through the host: `ping`, `traceroute` and `mtr` go out through the host's network; `install`, `system upgrade` and `system dataplane restart` run in the host's VTY, in the same terminal (for an account with `operator` that is not root, the upgrade and the dataplane restart run on the host as a unit of their own, and the VTY shows what it writes); `start shell` opens a shell on the host, and only for `root` and for accounts with the `administrator` role - any other account gets the refusal, and a command it passes through `ssh` is executed by the VTY, with its role, and not by a shell. If the container is not up, the VTY runs on the host, and nobody is locked out. To move the VTY back to the host on a box: `touch /etc/prisma-routing/vty-on-host`.

```
docker ps --format "{{.Names}} {{.Status}}"
```

On a healthy box, the list shows `prisma-routing_vpp_1` (the dataplane), `prisma-routing_frr_1` (routing), `prisma-routing_mgmt_1` (the VTY) and `prisma-routing_logger_1` (the exporter of the CGNAT records over TCP, syslog and UDP), all `Up`; with PPPoE configured, also `prisma-routing_bng_1`. Without the `logger` the box keeps recording: the dataplane itself goes back to sending the records, and `show cgnat logging` says who is sending.

Before compose sees the file, the unit does three things, and each one exists because a box that skipped that step came up wrong:


1. **loads the images** the medium brought (`/usr/lib/prisma-routing/images.tar.gz`) and writes the tag it found where compose reads it — without this the box would ask a registry for an image, and an appliance has no route to any;
2. **writes the device node of the card** this boot bound, because which node it is depends on the driver the box managed to use;
3. after coming up, **hands the binary API segment to the** `vpp` **group**, which is what lets an operator account configure the box.

### When the dataplane gave up

The containerized dataplane tries to come up five times. After that Docker gives up, and every 5 seconds the watcher checks: finding the dataplane stopped, it **records why** — the container state, the exit code and the last eighty lines the dataplane wrote — in `/var/log/prisma-routing/why-the-dataplane-stopped`, and only then gives the card back to the kernel, once per boot.

The same watcher handles two cases before that one. A dataplane that crashed and that Docker started again comes back with no configuration at all, and the watcher puts the configuration in effect on it, a few seconds later. And a dataplane that exited by itself with status 0, with nobody asking (Docker does not restart that one), is started again, up to five times per boot.

That file is the first thing to read on a box that came up without forwarding. Restarting the box erases the container log, and the file stays precisely because restarting is the first thing anyone does. When it exists, the VTY and the self-test point to it instead of telling you to look at the container log, which on that box is empty.

Two decisions worth understanding:

* **No unit "pulls in" a dataplane.** `Requires=` and `Wants=` *start* what they name: on a containerized box that would bring up a second dataplane beside the one running. What exists is `After=`, which only orders.
* **There is no** `**ExecStop**` **that erases configuration.** The configuration lives in VPP. Stopping the service does **not** erase production pools — removing a pool is an operator action, through the VTY.

### Going back to the units

Two commands, and the box keeps answering through the card after them:

```sh
systemctl disable --now prisma-routing-containers.service
systemctl enable --now vpp.service frr.service
```

These two commands are walked through at every release, on a really installed box, which is then checked: it answers through the card again and applies the saved configuration at boot again. A way back nobody has walked is not a way back.

`prisma-routing.service` waits for the dataplane to **accept commands** before applying configuration: the container is created before the VPP inside it is serving — and, with the units, systemd considers `vpp.service` started as soon as the process comes up. In both cases the CLI socket and the plugins take a little longer, and applying before that fails intermittently.

That wait **explains itself on the console**, which is where the person is:

```
waiting for the dataplane to accept commands
(VPP is up; its CLI socket and plugins take a moment longer)
still waiting: 5s of at most 60s
the dataplane answered after 5s
```

Three outcomes, stated in different ways: a wait short enough for nobody to notice **says nothing**; one that ends normally **leaves no warning**; and a timeout says what it cost — *the CGNAT configuration was NOT applied*.


:::info
The 60-second limit is generous on purpose: VPP answers in 5 to 21 seconds on a VM without hugepages and with one worker, and a box with 32 GB of hugepages and sixteen workers takes longer.

:::

The tuning runs at every boot precisely so that a change in `tune.env` or a NIC swap is honored.

### `rx queues`: what the card opened, not just what was asked for

The self-test reads, from the running dataplane, how many receive queues each card actually opened, and compares it with what the boot tuning asked for that card:

```
  [ ok ] rx queues: 1 of 1 on enp6s0, as requested (1)
```

`1 of 1` is what the card opened and the maximum it has; the name is the one the dataplane gives the card, which is the name it had in Linux. When what was opened differs from what was asked, the line becomes a warning and says why it matters:

```
  [warn] rx queues: 1 of 1 on enp6s0, 4 requested
         the tuner asked for one queue per worker, capped at
         what the card reported, and the dataplane opened 1:
         at most 1 worker(s) receive from this card, and the
         other workers receive nothing from it.
```

The boot tuning sizes the workers by the processor and asks for one queue per worker, capped at what the card reported. Each queue is handed to one worker: a card with fewer queues than requested delivers what it has, only that number of workers receive from it, and the others receive nothing from that card. The box forwards, but with a fraction of what the processor could do.

There is a worse case: the driver refuses the card and opens no queue at all, although the dataplane still lists the count it was configured with. The self-test reads the driver state along with the count and treats this as a failure, not as an open queue:

```
  [FAIL] rx queues: none opened on enp6s0
        'show hardware-interfaces' marks the card pmd-init-fail, so the
        1 of 1 it lists were configured and never opened:
        the driver refused the port and the card carries no
        traffic. 'journalctl -u vpp' has the driver's reason.
```

That same card appears as an interface in `error` state, a few lines below.

The word `requested` is reserved for the box on which nothing could be read. The number is what was **asked for**, and the line below says that is all it is:

```
  [ ok ] rx queues requested: num-rx-queues 4
         what the dataplane opened could not be read: it is not
         answering, so the count in effect is unknown on this box.
```

On a box that handed no card to the dataplane, and so asked for nothing, the line says so in full instead of coming out empty:

```
  [ ok ] rx queues requested: default (1 per interface, one worker takes all)
         the dataplane holds no card that reports its queues, so
         there is no count in effect to read back.
```

In that same boot, what the box **asked for** and what it **got** are checked against each other — and what is read back is what the **kernel** is doing, not what the generated file asked for. A parameter can get lost in three places: `update-grub` did not run, the box has not rebooted since, or the kernel saw it and refused it. An appliance that calls itself tuned when the kernel did not accept the parameter is worse than one that says nothing.

There are **four** answers per rule, and none of them can be mistaken for another:

| Line in the self-test | What it means |
|-----------------------|---------------|
| `[ ok ] every tuning rule this box can read back is in effect (2)` | everything that could be checked is in effect, and it says how many rules there were |
| `[warn] requested and NOT in effect: isolcpus` | it was asked for and the kernel is not doing it. The line below says what it is doing instead |
| `[info] cannot be read on this box: nohz_full` | this box exposes no way to read whether it took. It is neither "took" nor "did not take" |
| `[info] not requested on this box: 99-prisma-routing.conf` | nobody asked for this tuning here. A deliberate box cannot look like a broken box |

Measured on a box whose kernel refused the isolation:

```
  [warn] requested and NOT in effect: isolcpus
         cpu(s) 1-3 were asked for and the kernel is not isolating them
```

The green line **does not appear** beside a refused rule: a box with half its tuning on the floor is not a tuned box. And two rules fall into `cannot be read` on real hardware — `rcu_nocbs`, which has no reading outside a root-only debugfs, and the `irqbalance` CPU list, which lives in the daemon's environment.

Three other lines are worth recognizing on the console:

| What appears | What it means |
|--------------|---------------|
| `deep C-states left enabled on purpose` | you set `PRISMA_LOW_LATENCY=0` and the box is doing what it was told. It is not a warning |
| `booted a command line older than that file` | `tune.env` was edited and the box has not rebooted since. Reboot for it to take effect |
| `the kernel exposes no idle-state driver` | on a virtual machine there is no power state to turn off, so this tuning changes nothing there |

A value the box does not accept in `tune.env` also shows up there, with the values it accepts in its place. What each variable accepts is in *Sizing and requirements*.

### When the whole boot line was lost, it is **one** line

If the generated file asks for eleven parameters and the boot brought none of them, that is a single fact about the box — `update-grub` did not run, or it has not rebooted since — and not eleven facts. The self-test says it once:

```
  [warn] requested and NOT in effect: the kernel command line
         the generated file asks this boot for 11 parameter(s) and it carries
         none of them: update-grub has not run since that file was written, or
         the box has not rebooted since. Run update-grub and reboot
```

Eleven copies of the same sentence on an eighty-column console are twenty-two lines pushing everything else off the screen, and a screen that does not fit is a screen nobody reads.

### And when the checker itself is not there

Two lines separate *"the tuning did not take"* from *"nobody managed to check"*:

| Line in the self-test | What it means |
|-----------------------|---------------|
| `[warn] prisma-routing-tune is not on this box, so what the kernel did with the tuning cannot be read here at all` | there is no checker on this box. Nothing was measured |
| `[warn] prisma-routing-tune could not say what tuning is in effect, so this box is unmeasured rather than confirmed` | the checker is there and did not answer. It was not measured either |

Neither of the two says the tuning is in effect, and neither says it is not. An **unmeasured** box and a **checked and good** box cannot look the same on screen, which is what the absence of a line would do to both.

There is also a fifth answer that a delivered box should not see:

```
  [warn] no way to read back a parameter this box sets: <parameter>
```

It means the box writes a parameter for which there is no read-back — that is, something it asks for and will never be able to check. If it appears, what is happening is that the box gained a new tuning without gaining its checker.

# See also

* [Operations and troubleshooting](/s/wiki/doc/operations-and-troubleshooting-kql3GmIqmX) — the page that brings this subject together
