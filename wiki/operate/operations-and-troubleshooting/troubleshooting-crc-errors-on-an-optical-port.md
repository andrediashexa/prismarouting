# Troubleshooting: CRC errors on an optical port

This page shows how to find the cause of CRC errors on an optical port, by comparing the light leaving one side with the light arriving at the other.


:::info
**In short:** a **CRC** error is a frame that arrived corrupted. On an optical port, it is almost always the physical layer: dirty, bent or damaged fiber, a badly seated connector, or a module at the end of its life, on this side or the other.

:::

This diagnosis was born from a real case: an X520 port counting 0.58% of frames with CRC errors, and nobody could read the optical power on the box side to compare with the switch's.

# Step by step


1. **Look for the note.** `show interface` shows the note when the rate goes above 0.01% since the counters started.
2. **Read the light on both sides.** `show interface <name> transceiver` gives the RX power (light received) on **this** side, and the TX power (light transmitted). On the switch on the other side:
   * Huawei: `display transceiver interface <port> verbose`
   * Junos: `show interfaces diagnostics optics <port>`
3. **Compare.** The RX on one side should be the other side's TX minus the link loss (fiber and connectors, a few dB on a short link).
4. **Look at the state of each line.** It says whether the module itself considers the value out of range: `low warn` before `low alarm`.

| What you see | What it means | What to do |
|--------------|---------------|------------|
| RX far below the other side's TX | loss along the path | clean and reseat the connectors, replace the patch cord |
| normal RX on both sides, and the CRC continues | the problem points to one of the modules | check the modules on both sides |

# The reading does not stop forwarding

There is no need to give the card back to Linux to use `ethtool -m`, which was the only way before 0.151.15 and brought the dataplane down. The same value goes through SNMP (`prTransceiver`, with items and triggers in the Zabbix template) and through the API (`ListTransceivers`).

# How to know it worked

After cleaning or replacing, read the light on both sides again (step 2). Each side's RX should be the other side's TX minus the link loss, with no `low warn` and no `low alarm`.

# See also

* [Troubleshooting: known symptoms](/s/wiki-en/doc/troubleshooting-known-symptoms-ReQUOz8F5b)
* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT)
