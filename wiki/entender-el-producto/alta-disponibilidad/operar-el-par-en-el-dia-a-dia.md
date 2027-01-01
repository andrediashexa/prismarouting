# Operar el par en el día a día

Esta página reúne los cuidados de rutina con un par activo/standby ya montado.


:::info
**En pocas palabras:** configuración idéntica y versionada, `peer.conf` siempre recopiado, `show cgnat ha` después de cada cambio y monitoreo en la dirección **propia** de cada equipo.

:::

# Cuidados de rutina

* **Mantenga la configuración de los dos equipos idéntica y versionada.** Vuelva a copiar el `peer.conf` siempre que modifique el compañero: el rechazo del `commit` solo ve lo que dice el archivo, y el archivo tiene antigüedad.
* **Verifique con** `**show cgnat ha**` **después de cada cambio.** Muestra el papel de cada enrutador virtual, la MAC virtual, la prioridad que el equipo está **anunciando** y si los dos mapean igual. La prioridad anunciada no es la configurada cuando algo rastreado está caído: un equipo que anuncia menos de lo configurado tiene un cable desconectado, no un problema de VRRP.
* **Para mirar un solo puerto**, `show interface <nome>` dice si ese puerto está reteniendo la dirección de servicio o esperando.
* **En el arranque**, el self-test de la consola dice si los enrutadores virtuales del archivo guardado están de verdad en el dataplane, y cuántos están reteniendo dirección y cuántos están de reserva. Un `vrrp` que el dataplane rechazó no aparece en `show running-config`; sin esa línea del self-test, el compañero quedaría solo sin que nadie lo supiera.
* **Para sacar a mantenimiento el equipo que tiene el servicio**, siga la receta *Hacer mantenimiento en un equipo que forma par*, en [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY): bajar la prioridad, verificar en los dos equipos, trabajar, restaurar.
* **Trate una conmutación como una ventana:** los suscriptores vuelven en las mismas direcciones, pero las conexiones en curso se caen.
* **Monitoree la dirección propia de cada equipo**, no la virtual.
* **Si usted opera BPA (modo dinámico)**, recuerde que el bloque **no** es reproducible por fórmula: ahí el failover sí cambia el bloque del suscriptor.

# Ver también

* [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) — la visión general
* [Montar un par activo/standby](/s/wiki-es/doc/montar-un-par-activostandby-RHAskyjrZc) — los pasos, en orden, con lo que hay que verificar en cada uno
