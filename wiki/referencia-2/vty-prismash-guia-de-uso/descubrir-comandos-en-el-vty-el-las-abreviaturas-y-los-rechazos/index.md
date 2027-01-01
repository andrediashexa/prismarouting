# Descubrir comandos en el VTY: el ?, las abreviaturas y los rechazos

Esta página muestra cómo la VTY lo ayuda a encontrar el comando correcto y qué rechaza en el momento en que usted escribe. Forma parte de [VTY prismash — guía de uso](/s/wiki-es/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC).


:::info
**En pocas palabras:** `?` lista lo que vale en ese punto, con una descripción. TAB completa la palabra. Las abreviaturas valen cuando sirven a una sola declaración. Un error de tipeo que pasaría el commit sin hacer nada (como un nombre de interfaz que no existe) se rechaza, con la lista de lo que el equipo tiene.

:::

# Un ejemplo rápido

Usted quiere configurar una interfaz, pero no recuerda el nombre. El `?` lista las que tiene el equipo, con el estado de cada una:

```
prisma# [edit] interface ?
  enp1s0  interface (up)
  enp2s0  interface (up)
  <interface>, or a name that creates one
```

Después, dentro de ella, puede abreviar:

```
prisma# [edit] interf enp1s0
prisma# [edit interface enp1s0] no shut
prisma# [edit interface enp1s0] descr uplink da transito
prisma# [edit interface enp1s0] mt 9000
```

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [El ? y el TAB: completar comandos, nombres y direcciones](/s/wiki-es/doc/el-y-el-tab-completar-comandos-nombres-y-direcciones-wPuEg81g2y) | Cómo completar una palabra, un nombre, una dirección, y qué quitar con `no` |
| [Qué lista el ? en cada nivel](/s/wiki-es/doc/que-lista-el-en-cada-nivel-4T1vI9npBy) | La lista dentro de una interfaz, las palabras que tiene todo nivel y los bloques de enrutamiento |
| [Abreviaturas en el VTY: qué vale y qué no](/s/wiki-es/doc/abreviaturas-en-el-vty-que-vale-y-que-no-jq0Yd6T5sh) | Cuándo se acepta una abreviatura, cuándo se rechaza y dónde la palabra va completa |
| [Rechazos en el momento: interfaz que no existe y línea de FRR](/s/wiki-es/doc/rechazos-en-el-momento-interfaz-que-no-existe-y-linea-de-frr-7I5bzvlFw2) | Qué verifica el equipo mientras usted escribe y en el `commit`, y qué pasa en el arranque |

# Ver también

* [VTY prismash — guía de uso](/s/wiki-es/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC): la página que reúne este tema
* [Modos y prompts de la VTY](/s/wiki-es/doc/modos-y-prompts-de-la-vty-ImxH7Chsr4): dónde está usted cuando escribe
