import time

from comandos import armar
from ventilador_esp32 import REPETICIONES, escribir, leer, preparar_radio, siguiente_contador

TRAMO_US = 250
TRAMOS_DE_PAUSA = 35
MEMORIA_RADIO = 64
UMBRAL_RECARGA = 32
RECARGA = 24


def empaquetar(codigo):
    bits = "".join("1110" if codigo >> posicion & 1 else "1000" for posicion in range(31, -1, -1))
    tramos = (bits + "1" + "0" * TRAMOS_DE_PAUSA) * REPETICIONES
    tramos += "0" * (-len(tramos) % 8)
    return bytes(int(tramos[inicio : inicio + 8], 2) for inicio in range(0, len(tramos), 8))


def preparar_paquete(largo):
    velocidad = 32 * TRAMO_US
    escribir(0x02, velocidad >> 8, velocidad & 0xFF)
    escribir(0x25, 0x00, 0x00)
    escribir(0x27, 0x00)
    escribir(0x30, 0x00)
    escribir(0x31, 0x40)
    escribir(0x32, largo)
    escribir(0x35, 0x80 | UMBRAL_RECARGA)


def transmitir(datos):
    escribir(0x00, *datos[:MEMORIA_RADIO])
    enviados = min(MEMORIA_RADIO, len(datos))
    escribir(0x01, 0x2B)
    limite = time.ticks_add(time.ticks_ms(), 1000)
    while time.ticks_diff(limite, time.ticks_ms()) > 0:
        estado = leer(0x3F)
        if estado & 0x08:
            return
        if enviados < len(datos) and not estado & 0x20:
            escribir(0x00, *datos[enviados : enviados + RECARGA])
            enviados += RECARGA
    raise OSError("El módulo no terminó de transmitir.")


def enviar(accion):
    codigo = armar(accion, siguiente_contador())
    datos = empaquetar(codigo)
    preparar_radio()
    preparar_paquete(len(datos))
    try:
        transmitir(datos)
    finally:
        escribir(0x01, 0x28)
    print("%-9s enviado sin DIO2: %08X" % (accion, codigo))
