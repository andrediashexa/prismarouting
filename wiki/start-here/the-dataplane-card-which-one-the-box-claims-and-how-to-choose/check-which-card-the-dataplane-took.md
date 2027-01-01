# Check which card the dataplane took

This page shows how to see which cards the dataplane claimed, and why. A single command answers.

```
show hardware
```

Besides listing the cards, the screen explains the decision. The box states both halves: what it took and what it left. A box that took a card silently would be worse than one that asks. And one that spared a card silently would leave you with no explanation for a missing card.

# What appears on each type of box

**Single-card box, installed with that card as the management network:**

```
The dataplane claims it. It is the only card this box has, and a reserve
never takes the last card.
```

**Box installed with no management network** (`none`, the default): the sentence says the dataplane keeps all of them and that no card is reserved for Linux. So the box is reached through the console.

**Box with several cards and one reserved at installation:** the screen counts the cards (`The dataplane claims 2 of this box's 3 cards`). Then it lists the claimed ones under `Claimed by the dataplane:` and the reserved one under

```
Reserved for Linux:
```

followed by the card's name and the sentence saying it is the management network the box was installed with.

# Card names

The name is always the one Linux gave the card (`enp4s0`, `enp2s0`). The box keeps that name for the cards the dataplane claims, too. That is the name they show under in `show interface` and in the `[edit interface enp4s0]` prompt.


:::info
The boot self-test says the same thing on the console. It is for whoever is looking at the screen and has not typed anything yet.

:::

# Next step

* [Choose the dataplane card](/s/wiki-en/doc/choose-the-dataplane-card-FGf1eCXizh), if the automatic choice does not suit you
* Go back to [The dataplane card](/s/wiki-en/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD)
