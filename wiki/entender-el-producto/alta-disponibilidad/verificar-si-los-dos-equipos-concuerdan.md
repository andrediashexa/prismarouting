# Verificar si los dos equipos concuerdan

Esta página muestra cómo el equipo compara su propia configuración con la del compañero, y cómo leer el `show cgnat ha`. Para quien mantiene un par.


:::info
**En pocas palabras:** copie la configuración guardada del compañero a `/etc/prisma-routing/peer.conf`. Entonces el `show cgnat ha` dice si una conmutación dejaría a cada suscriptor en la misma dirección y el mismo bloque, y el `commit` rechaza cambios que harían divergir al par.

:::

# La pregunta que responde la verificación

¿Una conmutación de equipo dejaría a cada suscriptor en la misma dirección pública y en el mismo bloque de puertos? `show cgnat ha` responde eso y nada más.

# Darle al equipo la configuración del compañero

Para comparar, el equipo necesita tener la configuración del otro. **VRRP no transporta ninguna configuración**: la RFC anuncia una prioridad y una dirección, y nada más. Así que la configuración del compañero llega como archivo:


1. En el otro equipo, ejecute `save`. Esto graba `/etc/prisma-routing/prisma-routing.conf`.
2. Copie ese archivo a `/etc/prisma-routing/peer.conf` de este equipo.

# El `commit` rechaza un cambio que haría divergir

En un equipo que forma par (con `vrrp` en alguna interfaz y un `peer.conf` legible), una candidata que mapearía suscriptores de forma diferente al compañero se **rechaza por el nombre del pool**.

`commit diverge` es la palabra de quien sabe lo que está haciendo. Existe porque dos equipos no se commitean en el mismo instante: toda ampliación correcta hace divergir al par entre el primer commit y el segundo. La página [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) describe el rechazo completo.

La misma comparación corre en `commit check` y en `commit`. Un cambio que aleja al par aparece en el momento en que se hace, y no en el momento en que se necesita el otro equipo.


:::info
**En un equipo que no forma par, esto es un aviso y nunca un rechazo**, a propósito. Sin `vrrp` en ninguna interfaz, un `peer.conf` ahí es material de comparación, y un archivo en `/etc` no crea una relación que la configuración no declara.

**En un equipo que forma par, es un rechazo, con una palabra que lo pasa por alto.** Toda ampliación de capacidad legítima aleja al par entre el primer commit y el segundo. Un rechazo sin salida saltaría en todo procedimiento correcto, y la forma de escapar de él sería dejar de copiar la configuración del compañero, lo que elimina la verificación, no la divergencia. Por eso existe el `commit diverge`.

:::

# Cómo leer el `show cgnat ha`

Ejemplo de dos equipos que divergen:

```
prisma> show cgnat ha
  this box
    mapping fingerprint  50e2b92f23c2707c
    pools                residencial

  role
    enp1s0 vrrp 1   master, holding the address
      address(es)        100.64.3.254
      virtual mac        00:00:5e:00:01:01
      priority           200

  peer, from /etc/prisma-routing/peer.conf
    mapping fingerprint  9e7394fc505d2eff
    pools                residencial
    copied               2026-09-12 09:14:31

  the pair
    every virtual router this box carries has one on the peer with the same id,
    the same address and a different priority

warning: pool 'residencial' does not map subscribers the same way on the two
    boxes, so a failover moves them to other public addresses and port
    blocks, and neither box logs anything
    this box: block-size 2048
    the peer: block-size 1024
```

| Parte | Qué dice |
|-------|----------|
| `this box` | La **huella digital** del mapeo de este equipo (un resumen numérico de la cuenta) y los pools |
| `role` | El papel de cada enrutador virtual, su dirección, la MAC virtual y la prioridad anunciada |
| `peer, from ...` | La huella digital del compañero, los pools y **cuándo se copió el archivo** |
| `the pair` | Si los enrutadores virtuales de los dos equipos forman un par de verdad |
| `warning: ...` | **Qué pool** difiere y **qué líneas** difieren |

Cuando los dos concuerdan, la última parte se reduce a una sola frase:

```
  the two boxes map every subscriber to the same public address and the same
  port block
```

# La pantalla también verifica los enrutadores virtuales

El archivo del compañero es la configuración que él guardó, así que también trae sus `vrrp`. Dos equipos que mapean igual a todos los suscriptores todavía pueden ser un par que nunca conmuta. Cuando todo está bien, aparece:

```
  the pair
    every virtual router this box carries has one on the peer with the same id,
    the same address and a different priority
```

Dos hallazgos posibles, ambos errores de configuración sin síntoma hasta el día en que importan:

* **La misma prioridad en los dos equipos.** La RFC 5798 desempata por la dirección de origen mayor. El par funciona, pero quién se queda con el servicio lo decide algo que nadie escribió. El primer failover cae donde lo ponga el direccionamiento.
* **Un** `**vrid**` **que solo uno de los equipos sostiene.** No existe standby para esa dirección: el equipo que la tiene está solo. Una dirección virtual diferente bajo el mismo `vrid` es este mismo hallazgo dos veces, una para cada equipo.

La comparación es por el `**vrid**` **y por la dirección**, nunca por el nombre de la interfaz. `enp1s0` aquí puede ser `enp2s0` allá y el par está bien.

# Próximo paso

* [Qué campos deben ser iguales en los dos equipos](/s/wiki-es/doc/que-campos-deben-ser-iguales-en-los-dos-equipos-hi3ypLVyqe)
