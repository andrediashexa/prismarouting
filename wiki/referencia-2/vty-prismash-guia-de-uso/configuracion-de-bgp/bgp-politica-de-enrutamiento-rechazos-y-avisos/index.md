# BGP: política de enrutamiento, rechazos y avisos

Esta página reúne lo que decide qué transporta una sesión BGP (la política de enrutamiento) y lo que el equipo rechaza o advierte antes de enviar la configuración al enrutamiento. Forma parte de [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx).


:::info
**En pocas palabras:** escriba la política en `policy-options` y aplíquela con `neighbor <vecino> import` o `export`. Las route-maps del propio enrutamiento también se aceptan. El equipo **rechaza** lo que dejaría una sesión muda en silencio (vecino sin AS, route-map que no existe) y **advierte** lo que es riesgoso pero puede ser a propósito (eBGP sin `maximum-prefix`).

:::

# Un ejemplo completo

Rechazar, en la entrada del tránsito, un prefijo de otro AS:

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list OUTRO-AS
prisma# [edit policy-options / prefix-list OUTRO-AS] 198.51.100.0/24
prisma# [edit policy-options / prefix-list OUTRO-AS] exit
prisma# [edit policy-options] community NOSSA members 65000:100
prisma# [edit policy-options] policy-statement DO-TRANSITO
prisma# [edit policy-options / policy-statement DO-TRANSITO] term sem-outro-as
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] from prefix-list OUTRO-AS
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] then reject
```

Y aplicarla en la familia de direcciones:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export PARA-O-TRANSITO
 exit-address-family
```

El term `sem-outro-as` rechaza `198.51.100.0/24`; todo lo demás que ningún term decide se **acepta**, como en Junos.

# Dónde está cada tema

| Página | Qué responde |
|--------|--------------|
| [BGP: policy-options en una sesión](/s/wiki-es/doc/bgp-policy-options-en-una-sesion-d9MWm3Pcjo) | El resumen de `policy-options` para BGP, cómo aplicarla y cómo verificarla |
| [BGP: la misma política exportada a OSPF e IS-IS](/s/wiki-es/doc/bgp-la-misma-politica-exportada-a-ospf-e-is-is-gUCIaixZGC) | Usar `policy-options` para redistribuir en el IGP |
| [BGP: route-maps y listas del enrutamiento](/s/wiki-es/doc/bgp-route-maps-y-listas-del-enrutamiento-oFQ4C01YCn) | La forma del propio enrutamiento, y lo que el `prismash` verifica en ella |
| [BGP: lo que se rechaza antes del enrutamiento](/s/wiki-es/doc/bgp-lo-que-se-rechaza-antes-del-enrutamiento-mn3jkySStQ) | Vecino sin AS, grupo inexistente, route-map que no existe |
| [BGP: aviso de sesión eBGP sin maximum-prefix](/s/wiki-es/doc/bgp-aviso-de-sesion-ebgp-sin-maximum-prefix-acsorowMqV) | Por qué advierte el equipo, y cuándo no aparece el aviso |

# Ver también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx): la página que reúne este tema
* [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN): la referencia completa de `policy-options`
