# Recipe: answering a court order

The question is always the same: *who was using public IP X, port Y, on date Z?* This recipe shows how to find the answer and how much it is worth as evidence.


:::warning
**The box's answer does not always hold for the past.** The two sources (the formula and the collector's records) are not worth the same, and confusing one with the other is the kind of mistake that only shows up in court.

:::

# Step by step


1. **Ask the box:**

   ```
   show cgnat translation 203.0.113.7 4200
   ```
2. **Read the kind of answer.** It says where the answer came from and how much it is worth:
   
   | The answer says | Where it came from | Valid for the past? | What to attach |
   |-----------------|--------------------|---------------------|----------------|
   | `FORMULA` + `past or present` | from the deterministic mode arithmetic, which is stable | **yes**, as long as you prove which configuration was in effect | the output of `show cgnat history` for that date |
   | `BPA` + `NOW ONLY` | the block was allocated on demand (a dataplane from before 0.156.3 prints `DYNAMIC` here) | **no**: it describes only the present | the IPFIX records that went to the collector |
   | `DETERMINISTIC RESERVE` + `NOW ONLY` | the port belongs to a reserve block of a deterministic pool, which the formula does not assign to anyone; the box says who holds that block now, if anyone does | **no**              | the records that went to the collector, as in dynamic mode |
3. **Attach the configuration trail**, when the answer is from the formula:

   ```
   show cgnat history          which configuration was in effect, and who put it there
   show cgnat history verify   checks the trail's hash chain and points to the first entry that does not match
   ```


:::info
**Deterministic pool with** `**reserve**`**: the port may not be from the formula.** Reserve blocks are handed out on demand, to subscribers who filled their own block, and the formula does not answer for them. `show cgnat translation` marks these ports as `DETERMINISTIC RESERVE` and says who holds the block now. What answers for a past instant are the `natEvent 16` and `natEvent 17` records that went to the collector, as in a dynamic pool.

:::

# How to know it worked

For the requested port you have either the `FORMULA` answer with the `show cgnat history` trail for the date (and `show cgnat history verify` with no broken entry), or the collector's allocation and release records covering that instant.

# See also

* [Where the records go: collector, transport and retention](/s/wiki-en/doc/where-the-records-go-collector-transport-and-retention-oXaUx9z75V)
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip)
