import time

import bluetooth
from machine import Pin

SEGUNDOS_REPOSO = 15
SEGUNDOS_BOTONES = 30
IRQ_SCAN_RESULT = 5

led = Pin("LED", Pin.OUT)
ble = bluetooth.BLE()
vistos = {}


def anotar(evento, datos):
    if evento != IRQ_SCAN_RESULT:
        return
    _, direccion, tipo, rssi, contenido = datos
    clave = (bytes(direccion), tipo, bytes(contenido))
    veces, mejor = vistos.get(clave, (0, -999))
    vistos[clave] = (veces + 1, max(mejor, rssi))


def escuchar(segundos):
    global vistos
    vistos = {}
    ble.gap_scan(segundos * 1000, 30000, 30000, False)
    time.sleep(segundos + 1)
    return vistos


def mostrar(mensajes):
    for (direccion, tipo, contenido), (veces, rssi) in mensajes:
        print("  %4d dBm x%-3d tipo %d %s %s" % (rssi, veces, tipo, direccion.hex(), contenido.hex()))


ble.active(True)
ble.irq(anotar)
led.off()

print("1) NO toques el control durante %d segundos..." % SEGUNDOS_REPOSO)
antes = escuchar(SEGUNDOS_REPOSO)
equipos_antes = {clave[0] for clave in antes}
print("   %d equipos, %d mensajes distintos." % (len(equipos_antes), len(antes)))

led.on()
print("2) AHORA apretá el mismo botón una y otra vez, pegado a la Pico (%d s)..." % SEGUNDOS_BOTONES)
durante = escuchar(SEGUNDOS_BOTONES)
led.off()

nuevos = [item for item in durante.items() if item[0] not in antes]
nuevos.sort(key=lambda item: -item[1][1])
print("3) %d mensajes que no estaban en reposo, los más fuertes primero:" % len(nuevos))
mostrar(nuevos[:30])

fuertes = sorted(antes.items(), key=lambda item: -item[1][1])
print("4) Los más fuertes durante el reposo, por si el control ya transmitía:")
mostrar(fuertes[:8])

ble.active(False)
