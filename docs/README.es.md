# Synology Manager

**Una aplicación de escritorio para utilizar cómodamente las carpetas de un NAS en Linux Mint MATE.**

[English](../README.md) · [Русский](README.ru.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · Español · [Português](README.pt.md) · [简体中文](README.zh-CN.md)

**1.0.0-rc2 — versión preliminar para pruebas.** Licencia: **GPL-3.0-only**.
Proyecto comunitario independiente, sin afiliación ni respaldo de Synology Inc.

![](/docs/img/es.png)

## ¿Para qué sirve?

Un gestor de archivos puede abrir una carpeta de red mediante una dirección `smb://`.
Sin embargo, algunos editores de vídeo, bibliotecas multimedia y otros programas
funcionan mejor con rutas normales del sistema de archivos. Synology Manager monta
una carpeta SMB mediante CIFS de Linux y proporciona una ruta como `/mnt/nas/ARCHIVE`.

Está pensado para ordenadores cuyos NAS se encienden solo cuando hacen falta.
Un NAS apagado es un estado normal: el gestor espera a que su servicio SMB esté
disponible y puede conectarlo automáticamente. No exige que todos los NAS estén en
línea al iniciar sesión, no modifica `/etc/fstab` y no apaga físicamente los dispositivos.

## Funciones y funcionamiento

- Buscar servidores SMB o añadir un NAS por nombre de host o dirección IP.
- Obtener las carpetas compartidas, probar el acceso y guardar contraseñas en GNOME Keyring.
- Conectar automáticamente y mostrar estado, capacidad, espacio usado/libre y porcentaje.
- Mostrar primero los NAS disponibles, por orden alfabético dentro de cada grupo.
- Gestionar marcadores de Caja para recursos montados y disponibles, conservando los ajenos.
- Desconectar de forma normal y bloquear temporalmente la reconexión automática.
- Trabajar en la bandeja, iniciar al entrar en la sesión y abrir DSM en el navegador.
- Ofrecer siete idiomas de interfaz.

La interfaz se ejecuta como usuario normal. Un helper independiente, propiedad de root
y autorizado mediante Polkit, valida las solicitudes de montaje/desmontaje bajo
`/mnt/nas`. Las contraseñas no se incluyen en los argumentos de comandos ni en el JSON
de dispositivos. Los montajes utilizan `nosuid,nodev,noexec`.

Al desconectar se guarda primero el bloqueo del montaje automático. Un recurso ocupado
**no se desmonta por la fuerza**. El bloqueo sobrevive al reinicio del programa y se
levanta tras detectar un ciclo sin conexión/conectado o una conexión manual correcta.
Una interrupción de red puede parecer ese ciclo; no es un sistema de control de energía.

## Instalación

Sistema de destino: **Linux Mint 22.1 MATE / base Ubuntu 24.04**. Requiere Python 3,
GTK 3, PyGObject, Caja, Polkit, CIFS/Samba, Avahi, Ayatana AppIndicator y un Secret Service
como GNOME Keyring. Instale el DEB con apt para resolver las dependencias declaradas.
Otros escritorios aún no están validados. SMB1 no es compatible.

Descargue `synology-manager_1.0.0~rc2_all.deb` de **Releases** de este repositorio.
Desde la carpeta de descarga, usando su cuenta normal de escritorio:

```bash
sudo apt install ./synology-manager_1.0.0~rc2_all.deb
sudo usermod -aG synology-manager "$USER"
```

**Cierre la sesión del escritorio y vuelva a entrar.** Abrir otro terminal no basta.
Después abra Synology Manager desde el menú de aplicaciones o ejecute `synology-manager`.
Añada al grupo solo usuarios de confianza: permite solicitar montajes y desmontajes
NAS. **Nunca ejecute la interfaz con sudo.**

Si migra una instalación manual anterior, cierre el programa antiguo y ejecute
`synology-manager-setup` sin sudo. Se guardan copias de los lanzadores personales,
se cambian a la versión del paquete y se conserva la opción de inicio automático.
La carpeta anterior de código fuente no se elimina.

## Primeros pasos

1. Pulse **Añadir**, busque el NAS o introduzca su dirección y la cuenta SMB.
2. Obtenga las carpetas compartidas, seleccione una y pruebe la conexión. Guarde la
   contraseña en el llavero para conectar automáticamente. La lista inicial está vacía.
3. Haga doble clic para abrir el recurso en Caja. El menú del botón derecho incluye
   configuración, montaje automático/contraseña, eliminar la entrada, copiar ruta y **Abrir DSM**.
4. Antes de apagar un NAS, termine las transferencias y cierre los programas que lo usan.
   Pulse **Desconectar** y espere **Listo para apagar**. Compruebe también otros equipos
   que utilicen el NAS y apáguelo usted mismo.

Un NAS disponible aunque esté desmontado permanece en el grupo superior. Los tamaños
se muestran en GiB/TiB. DSM abre `http://<host-NAS>:5000/`; el navegador procesa las
redirecciones. Aún no se configuran puertos DSM personalizados. La contraseña SMB
no se envía al navegador.

Cerrar la ventana la oculta; **Salir** en la bandeja termina el programa. En ese menú
puede activar el inicio automático de la aplicación al entrar en la sesión. El elemento **🌐 Language**
no cambia con el idioma y muestra los nombres nativos de cada lengua. Después de
seleccionar una, salga y vuelva a abrir el programa. En el primer inicio se usa el idioma
del sistema si está disponible; en caso contrario, inglés. Los registros antiguos y
los diagnósticos externos conservan su idioma original.

## Actualizar y desinstalar

Cierre el gestor antes de instalar un nuevo DEB con apt. Se conservan configuración y
contraseñas. Antes de desinstalar, desconecte los recursos normalmente si es necesario,
desactive el inicio automático y cierre la aplicación:

```bash
sudo apt remove synology-manager
```

Configuración: `~/.config/synology-manager/`; registros: `~/.local/state/synology-manager/`;
contraseñas: GNOME Keyring. Ni siquiera purge elimina esos datos personales o archivos
del NAS, ni fuerza el desmontaje. La pertenencia al grupo se conserva; para retirarla:

```bash
sudo gpasswd -d "$USER" synology-manager
```

## Limitaciones e informes

Esta versión requiere pruebas reales de MATE, instalación/desinstalación, fallos de red
y uso prolongado. Algunas operaciones CIFS del núcleo pueden seguir bloqueadas pese a
un tiempo límite; cerrar la interfaz no las cancela. Los controles de versión de los
marcadores reducen conflictos con Caja, pero no forman una transacción común.
Se sigue investigando un aviso `Gdk-CRITICAL`. Un archivo de bloqueos dañado impide
iniciar la supervisión en lugar de permitir la reconexión sin aviso.

Los informes deben incluir versión, sistema y pasos para reproducir el problema.
Quite contraseñas, usuarios, direcciones privadas y rutas personales de los registros.
Más información técnica en inglés: [seguridad](SECURITY.md), [compilación](BUILDING.md),
[notas de versión](RELEASE_NOTES.md), [pruebas](TEST_STATUS.md).
Licencia completa: [LICENSE](../LICENSE).

## Contacto

GitHub: [kacmem](https://github.com/kacmem) · [dremov.p.v@gmail.com](mailto:dremov.p.v@gmail.com)
