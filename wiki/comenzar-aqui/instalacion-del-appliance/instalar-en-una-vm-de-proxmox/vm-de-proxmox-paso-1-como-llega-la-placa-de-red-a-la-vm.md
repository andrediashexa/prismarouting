# VM de Proxmox, paso 1: cómo llega la placa de red a la VM

La decisión que más pesa en el rendimiento de la VM: de qué forma la placa de red de tráfico llega hasta Prisma. Hay tres formas.

# Las tres formas

**Placa entera (PCI passthrough).** Proxmox entrega la placa física entera a la VM, que la usa como si estuviera en un servidor físico. Es lo más rápido. A cambio, esa placa queda solo para esa VM.

**SR-IOV.** Algunas placas pueden dividirse en varias "placas más chicas", llamadas **VFs** (funciones virtuales). Cada VF se entrega a una VM y funciona casi tan rápido como la placa entera. Así la misma placa física atiende a Prisma y a otras VMs.

**Placa virtual (virtio).** La VM recibe una placa de mentira, conectada a un bridge de Proxmox. Es lo más simple, pero cada paquete pasa por el switch virtual del host, y eso limita bastante cuántos paquetes por segundo puede tratar la VM.

# Comparando

|     | Placa entera | SR-IOV | virtio |
|-----|--------------|--------|--------|
| Rendimiento | igual a servidor físico | casi igual | bastante menor |
| ¿La placa queda solo para la VM? | sí           | no, solo la VF | no     |
| ¿Necesita placa especial? | no           | sí, con SR-IOV | no     |
| ¿La VM migra en caliente a otro host? | no           | no     | sí     |
| Buena para | producción   | producción | pruebas y gestión |


:::info
La **placa de gestión** (la que usa para acceder al equipo) puede ser siempre virtio: no lleva el tráfico de los suscriptores.

:::

# Próximo paso

[Paso 2: preparar el host](/s/wiki-es/doc/vm-de-proxmox-paso-2-preparar-el-host-l6dRZ7fZHe)
