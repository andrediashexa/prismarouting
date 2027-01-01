# Gestión en VRF: aplicar y verificar

Esta página aplica la gestión en VRF con seguridad y muestra cómo probar que salió bien. Usted está cambiando el camino por el que llega al equipo, así que aplique con ventana de vuelta atrás.

# 1. Aplique con `commit confirmed`


1. Aplique con una ventana de 10 minutos:

   ```
   commit confirmed 10
   ```
2. **Abra una sesión nueva** por la dirección de gestión, por IPv4 y por IPv6.
3. Confirme en esa sesión nueva:

   ```
   commit
   ```

La sesión en la que usted escribió el `commit confirmed` en general sigue viva durante el cambio. Pero lo que prueba que salió bien es una conexión nueva que llega por la VRF.

Si ya nada alcanza el equipo, nadie confirma, y en 10 minutos él deshace todo solo:

* la placa sale de la VRF;
* salen las reglas y los ajustes del kernel;
* en una placa solo del Linux, la default del instalador vuelve a la tabla principal.

El equipo vuelve a responder SSH, API y SNMP por la tabla principal. La vuelta atrás está armada en el equipo, no en su sesión: perder la conexión no la cancela. El mecanismo está en [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3).


:::warning
**Sacar la gestión de la VRF tira las sesiones SSH abiertas por ella.** Vale para un `commit confirmed` que expira y para `no vrf` dentro de `management`. El equipo atiende las conexiones nuevas por la tabla principal.

:::

# 2. Guarde

`commit` hace que valga; solo `save` hace que sobreviva al reinicio. Después de confirmar, en el modo operacional:

```
save
```

Un `save` dentro de la ventana del `commit confirmed` graba un cambio todavía no confirmado, y el equipo avisa. Confirme primero, guarde después.

# Cómo saber si salió bien


1. **El equipo dice dónde está la gestión:**

   ```
   show system management
   ```

   Con la gestión en la VRF y todo vigente, la pantalla es:

   ```
   configured:
     management VRF       mgmt, table 100
   in effect:
     the box's own        by table 100, after main without its default
     listeners            answer on a VRF, and may bind its addresses
     IPv6 addresses       kept when a card moves between VRFs
     interfaces in it     enp1s0
   ```

   `configured` es lo que pide la configuración; `in effect` es lo que el host tiene ahora. Si los dos difieren, la pantalla termina diciéndolo. Un `commit` que cambie `system` > `management`, o el próximo arranque, los pone de acuerdo. Sin gestión en VRF, la línea `management VRF` dice `none: the main table`.
2. **La default de los suscriptores está en el dataplane:**

   ```
   show route 0.0.0.0/0
   ```

   Con más de una tabla, la pantalla separa las VRF. En la tabla principal, la default tiene que apuntar al upstream (`203.0.113.254` en el ejemplo), no al gateway de gestión, y no puede estar descartando. Las rutas de la gestión están en el enrutamiento, en `show ip route vrf mgmt`.
3. **La gestión responde:** desde afuera, abra un SSH nuevo a `192.0.2.10` y otro a `2001:db8:6::10`. Si usa SNMP, haga una consulta a cada una.


:::success
`show system management` con `in effect` igual a `configured`, la default de la tabla principal apuntando al upstream y un SSH nuevo entrando por las dos direcciones de gestión: los suscriptores tienen la tabla principal solo para ellos, y la gestión tiene su propio camino.

:::

# Próximo paso

[Gestión en VRF: lo que llega, lo que sale y el arranque](/s/wiki-es/doc/gestion-en-vrf-lo-que-llega-lo-que-sale-y-el-arranque-tkvhiOntiY)
