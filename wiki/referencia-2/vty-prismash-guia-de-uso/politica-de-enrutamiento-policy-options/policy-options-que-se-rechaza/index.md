# policy-options: qué se rechaza

Esta página explica los rechazos de una política de enrutamiento: lo que el equipo no acepta, el mensaje que muestra y qué hacer. Forma parte de [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN).


:::info
**En pocas palabras:** el equipo rechaza en dos momentos. **En el prompt**, lo que está mal escrito o no cabe en el lugar donde se aplicó: no se guarda nada en la candidata. **En el** `commit`, lo que solo se puede ver con todo junto (una lista que no existe, políticas que se llaman en círculo): no se aplica nada.

:::

# Un ejemplo

Una red con bits de host en una lista:

```
prisma# [edit policy-options / prefix-list CLIENTES] 10.0.0.1/8
```

El equipo responde `'10.0.0.1/8' is not a network (address/length, host bits zero)` y no guarda nada. Lo correcto es `10.0.0.0/8`.

# Dónde está cada rechazo

| Página | Qué lista |
|--------|-----------|
| [policy-options: rechazos al escribir la política](/s/wiki-es/doc/policy-options-rechazos-al-escribir-la-politica-BkkX6f2Ag3) | Nombres, valores, condiciones y acciones mal escritos |
| [policy-options: rechazos al aplicar la política](/s/wiki-es/doc/policy-options-rechazos-al-aplicar-la-politica-HtLTyaGXbx) | Lo que no cabe en el lugar donde se aplicó la política, incluso en el `vrf-import` |
| [policy-options: rechazos en el commit](/s/wiki-es/doc/policy-options-rechazos-en-el-commit-YjWghg5bCN) | Lo que solo aparece con la configuración completa, y lo que rechazó el enrutamiento |

# Lo que solo existe en BGP, exportado a un IGP

Una ruta de OSPF o de IS-IS no tiene community, AS-path, preferencia local ni próximo salto de BGP. Un term que habla de esas cosas se rechaza en el momento del `export`. El equipo responde `this policy cannot be exported into isis; nothing staged` (u `ospf`) y, debajo, una línea por cada term culpable, que indica el term y lo que en él `is for BGP routes`.

Lo que cuenta como exclusivo de BGP:

* **Condiciones:** `from community`, `from as-path`, `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from large-community`, `from extended-community`, `from validation-state`, `from source-vrf`.
* **Acciones:** `set local-preference`, `set community`, `set large-community`, `set extended-community`, `set as-path-prepend`, `set as-path`, `set med`, `set weight`, `set origin` y `set next-hop`.

También vale para las políticas que la exportada llama con `from policy` o que vienen después de ella en la cadena.

**Por qué rechazar y no ignorar:** ignorar la condición en silencio exportaría justamente lo que el term se escribió para retener. Si la misma lógica sirve para los dos, escriba dos políticas: una para el vecino BGP y otra para el IGP.


:::warning
**Verifique con** `show policy <política>` **y** `test policy` **antes del** `commit`. Una política aplicada en un vecino decide lo que transporta la sesión: un term que no hace lo que usted pensaba tira o filtra prefijos en toda la sesión.

* El term se puede escribir antes de la lista que cita, pero el `commit` rechaza un term que cita una lista que no existe.
* Una `prefix-list` que existe y está **vacía** no coincide con ninguna ruta: el term que depende solo de ella no atrapa nada.
* En un vecino BGP, lo que ningún term decide se **acepta**. Para anunciar solo lo que dicen las listas, termine la política con un term que rechace el resto.

:::

# Ver también

* [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) — la página que reúne este tema
* [policy-options: show policy y los contadores](/s/wiki-es/doc/policy-options-show-policy-y-los-contadores-syaIHiarO2) — verificar antes del `commit`
* [policy-options: simular con test policy](/s/wiki-es/doc/policy-options-simular-con-test-policy-QTZFaGnKQ4) — probar una ruta term por term
