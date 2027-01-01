# Recipes: limiting an infected machine and changing timeouts

A host scanning the internet uses up its whole block and then asks for more. This page shows how to find the culprit, limit it and end its sessions, and how to change the pool's timeouts. Everything here is **applied in place**.

# Limiting an infected machine


1. **Find the culprit:**

   ```
   show cgnat top
   ```

   It lists the subscribers closest to filling their block, with the ports each one holds (for example `3/512`).
2. **Limit the pool's sessions:**

   ```
   configure
    nat
     cgnat
      pool residencial
       max-sessions 2000
       max-session-rate 200
       exit
      exit
     exit
    commit
   ```

   The limits apply to what is created afterwards: the sessions the host already has carry on.
3. **End the sessions it already has**, without touching the configuration. This needs an `administrator` or `cgnat-operator` account:

   ```
   clear cgnat subscriber 100.64.3.19
   ```

   Every session of that subscriber ends, on every worker, and the box says how many it ended.

On a BPA pool the block does not come back at once: it is held for the `block-holddown` and released with its release record in the log, as an ordinary expiry would.

# Changing timeouts

```
configure
 nat
  cgnat
   pool residencial
    timeout udp 300
    timeout tcp-established 7440
    timeout port-holddown 120
    exit
   exit
  exit
 commit
```


:::warning
**Be careful with** `**port-holddown**`**.** It is how long a released port waits before being reused. Too short, and the record of who used the port overlaps with the next owner's.

:::

# See also

* [When a subscriber's block fills up](/s/wiki-en/doc/when-a-subscribers-block-fills-up-NvSSgpWda1)
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y)
