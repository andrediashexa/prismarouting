# Cores and memory: what the dataplane uses

This page explains how many cores the box uses to forward, what is left for the control plane, and how it calculates the dataplane's memory. It is part of [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom).

Two terms appear in all the child pages:

* The **dataplane** is the part that forwards packets. Its **workers** are threads, one per core, that process packets without ever sleeping.
* The **control plane** is everything else: the system, routing, SSH, the VTY and the containers.


:::info
**In short:** by default the dataplane takes every physical core but one, and most of the RAM in hugepages. You change the split under `system` > `cpu` and `system` > `memory`, and the change takes effect on the next boot.

:::

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Cores: how many forward and how many are left](/s/wiki-en/doc/cores-how-many-forward-and-how-many-are-left-obadmlIgMJ) | The default split, and how to give cores back to the control plane |
| [Cores by role](/s/wiki-en/doc/cores-by-role-jiCsfrLEdx) | `system` > `cpu`: control plane, dedicated main thread and CGNAT workers |
| [Memory by role](/s/wiki-en/doc/memory-by-role-mK4ZSwfgBb) | `system` > `memory`: how much goes to the control plane, to CGNAT and to buffers |
| [The tune.env tuning file](/s/wiki-en/doc/the-tuneenv-tuning-file-DnGB2tlhiE) | What each variable accepts and how the self-test checks what the kernel did |
| [CGNAT memory: how the box calculates it](/s/wiki-en/doc/cgnat-memory-how-the-box-calculates-it-jtazNw5erT) | How many sessions fit, and the hugepages math step by step |

# See also

* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom): the page that brings this subject together
* [VM: the tuning the box suggests](/s/wiki-en/doc/vm-the-tuning-the-box-suggests-DqnFifMsNC): `show system tuning advice`
