# Verifying that the trail was not tampered with

This page shows how to prove that the configuration trail was not edited, and how to read each kind of problem the verification points out.


:::info
**In short:** `show cgnat history verify` checks the trail's chain of SHA-256 digests. It reports alteration, removal from the middle and truncation of the end separately. To prove the file is the same one, compare the head digest with a copy kept outside the box.

:::

# How the chain works

Each trail entry carries a sequence number and a SHA-256 digest over **the previous digest and its own text**. It is like a numbered seal in which each seal depends on the one before: changing one byte changes the digest of that entry and of all following ones. An alteration cannot be made to "close" just by fixing the line it is on.

# Verifying


1. Run the verification:

   ```
   show cgnat history verify
     7 entries checked, chain intact
     head  seq 7 sha256 4e98de83…81f4
   ```
2. Compare the head digest (`head`) with the copy in your remote syslog or in the NMS (`prAuditHeadDigest`).

# How to read the problems

Three ways for a trail to be wrong, reported **separately**:

| What was done | What is reported |
|---------------|------------------|
| the text of an entry was altered | `BROKEN at entry 2`: the whole entry, and that it does not match its own digest |
| an entry was removed from the middle | `BROKEN before entry 4`: the sequence jumps from 2 to 4 |
| entries were removed from the end | `TRUNCATED: the file ends at entry 5 and this dataplane wrote up to 7` |

The **sequence is checked before the digest**, and that order is the diagnosis. Removing an entry also breaks the digest of the following one; a verifier that looked at the hash first would report every removal as an alteration of the innocent line after the gap, sending whoever investigates to a line no one touched.

## Old entries and a trail with no chain

* Entries written before the chain existed remain readable and are reported as **not covered**, never counted as clean.
* A file with no chained entries at all is reported as `no chained entries: nothing here is covered`, never as intact, because losing the whole chain is the first thing someone would try.


:::info
**What this proves, and what it does not.** It detects a trail that was **edited**, and says where. What it does not do is prevent someone with write access to the file **and** to this algorithm from rewriting the whole trail, recomputing all the digests. A chain that verifies proves the file was not edited, not that it is the same file. Compare the head digest with the copy in your remote syslog.

:::

# How to know it worked

The output says `chain intact`, and the `head` `sha256` matches the one you kept outside the box.

# See also

* [The record format, failures and verifying the trail](/s/wiki-en/doc/the-record-format-failures-and-verifying-the-trail-NNPUdrWscP) — the overview
* [The configuration trail: who changed what](/s/wiki-en/doc/the-configuration-trail-who-changed-what-qFzhVY3T3c)
