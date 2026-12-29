# Physical server, step 4: writing the ISO and installing

From the downloaded ISO to a box ready to configure. It includes a detail that catches many people: the box needs to reboot **twice**.

# 1. Download and check the ISO

Download the newest ISO from <https://prismarouting.com.br/releases/latest/>, along with the `.sha256` file, and check the download is complete:

```
sha256sum -c prisma-routing-<version>.iso.sha256
```

The answer must be `OK`.

# 2. Boot from the ISO

Pick one:

* **USB stick:** write it with `dd if=prisma-routing-<version>.iso of=/dev/sdX bs=4M status=progress oflag=sync`, where `/dev/sdX` is the whole stick (take care not to pick the wrong disk).
* **IPMI, iDRAC or iLO:** mount the ISO as a virtual CD.

# 3. Install

At the prompt that appears, type `install` and answer the questions. When it asks about the **management card**, pick the port you will use to reach the box, not the traffic one. Each question is explained in [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB).

# 4. Reboot once more

After the first boot from disk, reboot again:

```
prisma> system reboot
```


:::warning
**Why two boots?** On the first one, the box studies your hardware and computes the best tuning. That tuning only takes effect on the next boot. Until then it runs in a safe, slower mode, and any performance test taken on it is misleading.

:::

# How to know it worked

| Command | What you should see |
|---------|---------------------|
| boot messages, on the console | no `[FAIL]` line    |
| `show interface` | the traffic ports in the list |
| `show system tuning advice` | no warning; if there is one, it says what to do |

Done. The next step is configuring: [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).
