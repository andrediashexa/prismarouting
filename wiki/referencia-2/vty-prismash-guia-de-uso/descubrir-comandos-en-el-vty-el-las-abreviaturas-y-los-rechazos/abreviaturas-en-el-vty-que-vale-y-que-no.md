# Abreviaturas en el VTY: qué vale y qué no

Esta página explica cuándo puede escribir solo el principio de una palabra y cuándo necesita escribirla completa. Úsela para escribir más rápido sin caer en una declaración equivocada.


:::info
**En pocas palabras:** una abreviatura que sirve a una sola declaración vale por la declaración completa. Si sirve a más de una, se rechaza con la lista de candidatos. Sus propios nombres, las líneas de FRR, los pools, las cuentas, los usuarios SNMP y los archivos de configuración no se abrevian.

:::

# Ejemplo

```
prisma# [edit] interf enp1s0
prisma# [edit interface enp1s0] no shut
prisma# [edit interface enp1s0] descr uplink da transito
prisma# [edit interface enp1s0] mt 9000
```

Es exactamente lo mismo que `interface enp1s0`, `no shutdown`, `description uplink da transito` y `mtu 9000`. El equipo completa la palabra antes de leer la línea.

Las palabras aceptadas son las mismas que el `?` y el TAB ofrecen en ese punto. Así, lo que el equipo acepta y lo que ofrece nunca discrepan.

# Lo que se guarda es la palabra completa

La abreviatura existe para sus dedos, no para el archivo. `show this`, `show configuration` y el archivo que graba `save` nunca muestran `no shut`:

* `mt 9000` aparece como `mtu 9000`;
* una interfaz encendida con `no shut` simplemente deja de tener la línea `shutdown`. El equipo solo escribe `shutdown` cuando la interfaz está apagada.

# Abreviatura ambigua: rechazada, con los candidatos

```
prisma# [edit interface enp1s0] i 1
error: an ambiguous abbreviation
    'i' begins 4 statements here: ip, ipv4, ipv6, isis
    type enough of one to tell them apart, or '?' to read what each does
```

El equipo no elige por usted. `ipv address 10.0.0.1/24` también se rechaza: son dos familias de direcciones, y adivinar pondría la dirección en la equivocada.

# Lo que **no** se abrevia

| Qué | Por qué |
|-----|---------|
| **Nombres que son suyos**, y no del equipo: el nombre de una interfaz, de un pool, de una cuenta | `show interface Te` busca una interfaz llamada `Te`; no se convierte en `show interface terse` |
| **Las declaraciones de FRR** dentro de un bloque de enrutamiento (`router bgp`, `route-map`, `router ospf`) | ahí vale la sintaxis completa de FRR, y la VTY modela solo una parte de ella; abreviar contra un modelo parcial cambiaría una declaración que el enrutamiento iba a ejecutar por otra |
| **Las declaraciones dentro de un pool, de una cuenta (**`**user**`**) y de un usuario SNMP (**`**snmp-user**`**)** | en esos tres bloques la palabra va completa |
| **Un archivo de configuración** editado a mano | el archivo se lee en cada arranque, sin nadie mirando; una abreviatura ahí se rechaza con la lista de lo que la interfaz entiende. Grabe siempre la palabra completa, como hace `save` |

Dentro de `interface`, en cambio, la abreviatura vale: `no shut` es `no shutdown`, y `bandwidth`, `link-detect` y las demás palabras de FRR siguen intactas hacia él.

# Ver también

* [Descubrir comandos en el VTY: el ?, las abreviaturas y los rechazos](/s/wiki-es/doc/descubrir-comandos-en-el-vty-el-las-abreviaturas-y-los-rechazos-5Ua7HWOTAy): la visión general
* [El ? y el TAB: completar comandos, nombres y direcciones](/s/wiki-es/doc/el-y-el-tab-completar-comandos-nombres-y-direcciones-wPuEg81g2y)
