# Recipe: a subscriber has no internet

This recipe tells a CGNAT problem apart from a network, outside plant or CPE (the customer's router) problem.

# Step by step


1. **Ask about the subscriber:**

   ```
   show cgnat subscriber 100.64.3.19
   ```
2. **Compare with the table:**
   
   | What it answered | What it means | What to do |
   |------------------|---------------|------------|
   | `not inside any configured pool` | no pool inside prefix covers this IP | check the pool prefix |
   | block and ports, with `sessions 0` | it translates, but nothing passes | run `show cgnat drops` (step 3) |
   | block full       | the port block is exhausted | raise `max-blocks` or use a larger `block-size` |
   | all normal       | the problem is not the CGNAT | look at routing, outside plant, CPE |
3. **If nothing passes, look at the drops:**

   ```
   show cgnat drops
   ```
   
   | Drop | What it means |
   |------|---------------|
   | `no pool for source address` | the pool's inside prefix is wrong |
   | uRPF | the source does not route back (**uRPF** drops packets whose source has no route back through the same interface) |
4. **Check the bypass.** Make sure their prefix has not ended up in a `bypass source` list. In that case it goes out untranslated and does not show up consuming a block.

# See also

* [Recipe: testing whether the box reaches a destination](/s/wiki-en/doc/recipe-testing-whether-the-box-reaches-a-destination-VIRVDaSqrW)
* [When a subscriber's block fills up](/s/wiki-en/doc/when-a-subscribers-block-fills-up-NvSSgpWda1)
