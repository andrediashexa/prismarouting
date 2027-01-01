# The box came up and does not forward

The box powered on, answers on the VTY, accepts configuration and passes no packets. This page gives the diagnostic order for that case. It is for whoever is at the console of a new or freshly restarted box.


:::info
**In short:** a box with no **dataplane** interface (the dataplane is the part that forwards the packets) looks like a working box. That is why the box itself tells you what it decided and why, in three places: the boot self-test, the `show interface` and `show hardware` screens, and the reason file when the dataplane gives up. The diagnosis is reading those places in order, fixing the cause and restarting the dataplane.

:::

# The diagnostic order

| Step | Page | What it answers |
|------|------|-----------------|
| 1    | [Does not forward: reading the boot self-test](/s/wiki-en/doc/does-not-forward-reading-the-boot-self-test-P4ZIjCrNNe) | What each `[warn]` and `[FAIL]` line on the console means, and what to do |
| 2 and 3 | [Does not forward: show interface and show hardware](/s/wiki-en/doc/does-not-forward-show-interface-and-show-hardware-AwmQL3Qt3P) | What the dataplane has, what Linux has, and why a card was not taken |
| 4    | [Does not forward: the dataplane gave up](/s/wiki-en/doc/does-not-forward-the-dataplane-gave-up-JpjYwsJWIa) | What the card watchdog does and where the reason file is |
| 5    | [Does not forward: the causes and the fix](/s/wiki-en/doc/does-not-forward-the-causes-and-the-fix-cXfdbDpcFa) | Hugepages, a card the driver refused, a card not taken, the SFP+ module, a missing card |
| 6    | [Does not forward: naming the card and restarting the dataplane](/s/wiki-en/doc/does-not-forward-naming-the-card-and-restarting-the-dataplane-5zrU0liQvq) | How to say which card to use, bring the dataplane up again and check |


:::info
**Which cards the box takes.** The box takes every PCI card it has, except one reserved for Linux, and never the last one. The reserved one is the management network card given during installation. On a box with a single card, it takes that card, and the management address goes along to the Linux side of the port.

:::

# How to know it worked

```
show interface
show hardware
```


:::success
`show interface` lists the card with the state `up`, and not the phrase `the dataplane has no interface to forward on`; `show hardware` says the dataplane has the card. On the next boot, the self-test shows `[ ok ]` on the card line, `[ ok ] every tuning rule this box can read back is in effect` and no `[FAIL]`.

:::

# See also

* [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB): what the installation asks, including the management network that stays with Linux
* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom): memory, CPU and cards
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX): where to start when the problem is not the card
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD): when the fix is a current version
