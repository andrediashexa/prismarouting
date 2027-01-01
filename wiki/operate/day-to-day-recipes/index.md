# Day-to-day recipes

Concrete NOC tasks, with the commands in order and what to check afterwards. Every recipe assumes you are already at the VTY (the box's command line).


:::info
**In short:** find in the table the sentence that describes your problem and open the recipe. When a recipe says **applied in place**, the change takes effect without dropping anyone's sessions. When it says **window**, subscribers will notice.

:::

# Pick the recipe

| You need to… | Recipe |
|--------------|--------|
| answer a court order: who used IP X, port Y, on date Z | [Recipe: answering a court order](/s/wiki-en/doc/recipe-answering-a-court-order-NuLbSo7vBo) |
| understand why a subscriber has no internet | [Recipe: a subscriber has no internet](/s/wiki-en/doc/recipe-a-subscriber-has-no-internet-YHjVqk11Ha) |
| know whether the box reaches a destination (`ping`, `traceroute`, `mtr`) | [Recipe: testing whether the box reaches a destination](/s/wiki-en/doc/recipe-testing-whether-the-box-reaches-a-destination-VIRVDaSqrW) |
| open a port, turn off an ALG, leave a destination untranslated, unstick connections | [Recipes: adjustments for a customer](/s/wiki-en/doc/recipes-adjustments-for-a-customer-89xuE8Lobo) |
| contain an infected machine or change timeouts | [Recipes: limiting an infected machine and changing timeouts](/s/wiki-en/doc/recipes-limiting-an-infected-machine-and-changing-timeouts-iyK07s82n8) |
| grow the pool | [Recipe: growing the pool without dropping everyone](/s/wiki-en/doc/recipe-growing-the-pool-without-dropping-everyone-a7YGbZigMp) |
| work remotely without locking yourself out, undo, or do maintenance on a box in a pair | [Recipes: changing things safely](/s/wiki-en/doc/recipes-changing-things-safely-zthuICYmoQ) |
| find a line in a large configuration | [Recipe: filtering the output of a show](/s/wiki-en/doc/recipe-filtering-the-output-of-a-show-LMWufzMJa3) |
| create an account that only touches CGNAT | [Recipe: adding a CGNAT operator](/s/wiki-en/doc/recipe-adding-a-cgnat-operator-Ld1PQdSkau) |
| send the CGNAT records to a collector | [Recipe: pointing the log to a collector](/s/wiki-en/doc/recipe-pointing-the-log-to-a-collector-4Hp2t0dcZU) |

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm): how to read each answer
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y): the reference for the fields used here
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1): why `commit` and `save` are two steps
