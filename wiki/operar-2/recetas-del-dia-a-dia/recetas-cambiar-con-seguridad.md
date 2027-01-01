# Recetas: cambiar con seguridad

Tres recetas para cambiar el equipo sin sustos: hacer cambios a distancia sin quedarse afuera, deshacer un cambio y hacer mantenimiento en un equipo que forma par.

# Cambiar una máquina remota sin quedarse afuera

```
configure
 ... el cambio ...
 commit confirmed 10
```

* Si sigue teniendo acceso, confirme con `commit`.
* Si lo pierde, espere 10 minutos, y la máquina vuelve sola al estado anterior. Esto vale **aunque ya no tenga ninguna sesión abierta**, y aunque la máquina se reinicie en medio de la ventana. El plazo queda grabado en el equipo, no en la sesión que hizo el cambio.

Quien entre a la VTY mientras la ventana esté abierta recibe el aviso ya en el banner, con la hora en que la máquina va a deshacer.


:::warning
**No use** `**save**` **antes de confirmar.** La vuelta atrás devuelve lo que está vigente y no reescribe el archivo de arranque. Guardar un cambio no confirmado lo trae de vuelta en el próximo reinicio. Confirme primero, guarde después; el `save` avisa si usted invierte el orden.

:::

# Deshacer un cambio

```
show rollback           revisiones disponibles (las 20 más recientes)
rollback 0              carga la última confirmada en la candidata
show configuration compare
commit
```

El `rollback` **no aplica solo**. Carga la revisión en la **candidata** (la configuración en edición, todavía no aplicada), que usted revisa y aplica como cualquier edición.

# Hacer mantenimiento en un equipo que forma par

El equipo que usted quiere tocar tiene la dirección de servicio. Pase el servicio al compañero antes, en lugar de tirar el equipo y descubrir después si el par funcionaba.


1. **Baje la prioridad:**

   ```
   configure
    interface enp1s0
     vrrp 1 priority 50
     exit
    commit
   ```

   El equipo avisa lo que eso cuesta antes de aplicar:

   ```
     changing vrrp 1 on enp1s0 restarts it: this box stops advertising while it is
     rebuilt, the peer takes the address, and preempt hands it back - two
     elections, a few seconds apart
   ```
2. **Verifique en qué equipo quedó el servicio:** `show cgnat ha` en los dos. Solo entonces haga el mantenimiento.
3. **Al final, devuelva la prioridad:**

   ```
   configure
    interface enp1s0
     vrrp 1 priority 200
     exit
    commit
   ```

Con `preempt` activo, que es el valor por defecto de este equipo, **retoma** la dirección apenas vuelve a anunciar la prioridad mayor. Por eso la configuración es la afirmación de quién debe quedarse con el servicio: el par termina donde dice la configuración, y no donde lo dejó la última falla.


:::warning
**Las conexiones en curso se caen en las dos conmutaciones.** El suscriptor mantiene la misma dirección pública y el mismo bloque de puertos (es lo que preserva el modo determinístico), pero las sesiones en curso no sobreviven. Trátelo como una ventana, y no como una operación transparente.

**El cambio tiene que ir a los dos equipos.** Si usted cambia un pool en un equipo que forma par, el `commit` rechaza mientras el compañero no coincida, y `commit diverge` es la palabra de quien sabe lo que está haciendo. Aplique el mismo cambio en los dos lados, y copie el `peer.conf` de nuevo después.

:::

# Ver también

* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3)
* [Montar un par activo/standby](/s/wiki-es/doc/montar-un-par-activostandby-RHAskyjrZc)
