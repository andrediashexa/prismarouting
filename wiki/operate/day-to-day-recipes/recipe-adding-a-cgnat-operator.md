# Recipe: adding a CGNAT operator

This recipe creates an account that can only touch CGNAT, with SSH key login.

# Step by step


1. **Create the account with the role:**

   ```
   configure
    user joao
     role cgnat-operator
     ssh-key ssh-ed25519 AAAAC3Nza... joao@noc
     exit
    commit
    exit
   save
   ```
2. **If you are going to use a password**, it is a **crypt hash**, never clear text. Generate the hash with:

   ```sh
   openssl passwd -6
   ```


:::warning
**Without the** `**role**` **line, the account logs in read-only.** The `role` is what decides what it can change. `commit` materializes it in the system groups, adding the ones the role requires and removing the ones it no longer requires.

:::

| `role` | Can change |
|------|------------|
| `administrator` | everything: routing, system, accounts and CGNAT |
| `cgnat-operator` | CGNAT only |
| absent | read-only  |

# How to know it worked

Run `show running-config`: the role appears inside the account's block.

A promotion made directly in the group, outside the VTY, is undone at the next commit.

# See also

* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip)
