# Núcleos por rol

Esta página muestra cómo repartir los núcleos entre el plano de control, el thread principal del dataplane y los workers, en `system` > `cpu`.

# El orden del reparto

Los núcleos físicos del procesador que atiende la placa se reparten en este orden:


1. primero los del **plano de control**;
2. después, si se pide, uno solo para el **thread principal del dataplane**;
3. el resto se vuelve **worker**.

Vea cómo queda un equipo de 4 núcleos con la configuración del ejemplo de abajo (`control-plane 2` y `main-thread dedicated`):

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph linux["Con Linux"]
        C["Núcleos 0 y 1<br/><small>plano de control:<br/>sistema, enrutamiento, SSH, VTY</small>"]
    end
    subgraph iso["Aislados para el dataplane"]
        M["Núcleo 2<br/><small>thread principal</small>"]
        W(["<b>Núcleo 3</b><br/><small>worker</small>"])
    end
    M -- "una vez por segundo<br/>detiene los workers y expira sesiones" --> W
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class W prisma
```

# Los comandos

```
prisma# [edit] system
prisma# [edit system] cpu
prisma# [edit system / cpu] control-plane 2
prisma# [edit system / cpu] main-thread dedicated
prisma# [edit system / cpu] commit
```

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `control-plane <n>` | Cuántos núcleos físicos quedan para el sistema, el enrutamiento, el SSH, la VTY y los contenedores | `1`         |
| `main-thread shared` | El thread principal del dataplane comparte el primer núcleo del plano de control | sí          |
| `main-thread dedicated` | El thread principal recibe un núcleo solo para él, aislado como el de un worker. Cuesta un worker | no          |
| `workers <n>` | Como máximo `n` workers. Los núcleos que sobran quedan para Linux, sin aislar | un worker por núcleo restante |
| `cgnat-workers <n>` | Cuántos workers traducen. Los demás solo reciben de la placa y entregan al worker dueño del suscriptor | todos hacen las dos cosas |
| `no control-plane`, `no main-thread`, `no workers`, `no cgnat-workers` | Vuelve al valor por defecto |             |

# Por qué darle un núcleo al thread principal

Una vez por segundo detiene los workers para expirar sesiones, y el reenvío espera mientras no corre. Si comparte núcleo con el enrutamiento, espera al enrutamiento: con una tabla BGP llena convergiendo, eso se nota. En un núcleo solo para él, no espera a nadie.

# Workers de RX y workers de CGNAT

Por defecto, todo worker recibe paquetes de la placa (RX) y también traduce. Con `cgnat-workers <n>`:

* los últimos `n` workers quedan solo con la traducción;
* los demás solo reciben y entregan cada paquete al worker dueño de ese suscriptor.

Eso cuesta una entrega entre workers por paquete. Si compensa depende del tráfico y de la máquina, y es exactamente lo que mide un benchmark al comparar las dos formas.

Medido en un laboratorio con tres workers y el 0 solo recibiendo: todo paquete entró por el worker 0, la traducción ocurrió solo en los workers 1 y 2, y el pool dinámico quedó repartido entre esos dos.

Pedir tantos workers de CGNAT como tiene el equipo no separa nada: al menos uno tiene que recibir, y el equipo lo dice en el informe de arranque.

# El worker va primero

En un equipo demasiado pequeño para lo que se pidió, el equipo mantiene al menos un worker. Renuncia primero al núcleo dedicado y después a núcleos del plano de control, y lo dice en el informe de arranque con una línea `WARNING`.

# Cuándo vale el cambio

El cambio va a `tune.env` (`PRISMA_CONTROL_PLANE_CORES`, `PRISMA_MAIN_THREAD` y `PRISMA_CGNAT_WORKERS`) y **vale en el arranque siguiente**, como todo lo que es aislamiento de núcleos.


:::warning
Vale la misma regla de [Núcleos: cuántos reenvían y cuántos sobran](/s/wiki-es/doc/nucleos-cuantos-reenvian-y-cuantos-sobran-YvIgpjOwRA): quitar núcleos del plano de control aísla núcleos que no estaban aislados, y eso pasa por un arranque en modo conservador antes del plan completo.

:::

# Cómo saber si salió bien

`show system cpu` muestra lado a lado lo que está configurado y lo que está corriendo en este arranque:

```
prisma> show system cpu
configured, in effect from the next reboot:
  control-plane cores   2
  VPP main thread       dedicated
  VPP workers at most   every core left
  CGNAT workers         all, each also receiving
this boot:
  VPP main thread       core 0
  VPP workers           1-3
  translating workers   all of them
  isolated from Linux   1-3
  control plane held to 0
```

`show system tuning advice` dice si el layout que está corriendo es el que debería tener el equipo (workers desiguales, colas que no coinciden, thread principal de más o de menos), con la línea de la VTY que lo cambia. También trae una tabla de 4 a 32 vCPUs con el reparto recomendado y los workers que el ajuste del equipo le quita a cada una. En una VM, trae además la fijación de CPUs para el hipervisor: vea [Ejecutar Prisma Routing en una máquina virtual](/s/wiki-es/doc/ejecutar-prisma-routing-en-una-maquina-virtual-et1W8N6fwr).

# Próximo paso

[Memoria por rol](/s/wiki-es/doc/memoria-por-rol-LbMbYaDHJc)
