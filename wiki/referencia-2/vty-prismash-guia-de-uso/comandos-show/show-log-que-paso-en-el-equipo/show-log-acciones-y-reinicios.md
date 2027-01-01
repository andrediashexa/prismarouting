# show log: acciones y reinicios

Esta página muestra lo que registra `show log` cuando alguien actúa en el equipo y cómo guarda la causa de cada reinicio. Úsela para responder "¿quién cambió esto?" y "¿por qué se reinició el dataplane?".


:::info
**En pocas palabras:** cada commit, rollback, actualización y reinicio pedido queda en el registro, con quién y desde dónde. Un arranque del dataplane o del enrutamiento que nadie pidió sale como `unexpected`, en nivel `warning`: es ese el que vale la pena investigar.

:::

# Ejemplo

```
prisma> show log since 1d source vty | match rollback
```

Este comando muestra los rollbacks hechos por la VTY en el último día. Cada línea dice quién lo hizo y desde dónde, como `rollback to revision 1 committed (by ana, from ssh 192.0.2.7)`.

# Lo que se registra

| Evento | Ejemplo |
|--------|---------|
| commit, con comentario y ventana de confirmación | `configuration committed: first pool (by ana, from ssh 192.0.2.7)` |
| rollback aplicado | `rollback to revision 1 committed (by ana, from ssh 192.0.2.7)` |
| `commit confirmed` confirmado o vencido | `a commit confirmed 1 was not confirmed in time: the configuration before it was put back (from the box)` |
| reinicio, actualización, reboot y apagado pedidos | `system dataplane restart asked (by ana, from ssh 192.0.2.7)` |
| actualización terminada | `upgraded from 0.151.13 to 0.151.14 (from the box)` |
| el arranque | `the box booted; the reason recorded: system reboot by ana` |
| cada arranque del dataplane y del enrutamiento, **con la causa** | `the dataplane started again: system dataplane restart asked by ana from ssh 192.0.2.7` |

# La causa de un reinicio

**La causa se registra antes del reinicio.**


1. Quien pide (`system dataplane restart`, `system upgrade`, `system reboot`, por la VTY o por la API) escribe el pedido primero.
2. Cuando el equipo ve el dataplane o el enrutamiento levantados de nuevo, busca el pedido más reciente antes de ese arranque.
3. Ese pedido se convierte en la causa del arranque en el registro.

**Sin pedido, y lejos del arranque del equipo**, el arranque sale como `unexpected`, en nivel `warning`. Quiere decir que **nadie lo pidió**, y eso es lo que vale la pena investigar. El archivo `/var/log/prisma-routing/why-the-dataplane-stopped` suele decir el resto.

Un equipo que acaba de llegar a la 0.151.14 no sabe la causa de los arranques anteriores a ella, y no la inventa.

# Próximo paso

* [show log: lo que el equipo ve pasar](/s/wiki-es/doc/show-log-lo-que-el-equipo-ve-pasar-O75vGh6IHK) — enlaces, sesiones y el resto de lo que observa el equipo
