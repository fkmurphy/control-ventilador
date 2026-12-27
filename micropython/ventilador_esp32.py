import time

import esp32
from comandos import COMANDOS, armar
from machine import SPI, Pin

FRECUENCIA_HZ = 433920000
PIN_DATOS = 27
REPETICIONES = 5
CORTO_US = 260
LARGO_US = 750
PAUSA_US = 8800
POTENCIA_10_DBM = 0x88
ARCHIVO_CONTADOR = "contador.txt"

spi = SPI(2, baudrate=1000000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(23), miso=Pin(19, Pin.IN, Pin.PULL_UP))
seleccion = Pin(5, Pin.OUT, value=1)


def transferir(valores):
    respuesta = bytearray(len(valores))
    seleccion.off()
    spi.write_readinto(valores, respuesta)
    seleccion.on()
    return respuesta


def leer(registro):
    return transferir(bytes([registro & 0x7F, 0]))[1]


def escribir(registro, *valores):
    transferir(bytes([registro | 0x80]) + bytes(valores))


def preparar_radio():
    if leer(0x42) != 0x12:
        raise OSError("El módulo de radio no responde: revisá los cables.")
    paso = (FRECUENCIA_HZ << 19) // 32000000
    escribir(0x01, 0x08)
    escribir(0x01, 0x28)
    escribir(0x01, 0x29)
    escribir(0x06, paso >> 16 & 0xFF, paso >> 8 & 0xFF, paso & 0xFF)
    escribir(0x09, POTENCIA_10_DBM)
    escribir(0x31, 0x00)
    escribir(0x40, 0x00)


def encender_transmisor():
    Pin(PIN_DATOS, Pin.IN, Pin.PULL_DOWN)
    escribir(0x01, 0x2B)
    for _ in range(50):
        if leer(0x3E) & 0xA0 == 0xA0:
            return
        time.sleep_ms(1)
    raise OSError("El transmisor no quedó listo.")


def apagar_transmisor():
    Pin(PIN_DATOS, Pin.IN, Pin.PULL_DOWN)
    escribir(0x01, 0x28)


def pulsos(codigo):
    trama = []
    for posicion in range(31, -1, -1):
        trama += [LARGO_US, CORTO_US] if codigo >> posicion & 1 else [CORTO_US, LARGO_US]
    return (trama + [CORTO_US, PAUSA_US]) * REPETICIONES


def siguiente_contador():
    try:
        with open(ARCHIVO_CONTADOR) as archivo:
            contador = (int(archivo.read()) + 1) & 7
    except (OSError, ValueError):
        contador = 0
    with open(ARCHIVO_CONTADOR, "w") as archivo:
        archivo.write(str(contador))
    return contador


def modular(codigo, pin):
    salida = esp32.RMT(0, pin=Pin(pin, Pin.OUT, value=0), resolution_hz=1000000)
    try:
        salida.write_pulses(pulsos(codigo), 1)
        if not salida.wait_done(timeout=1000):
            raise OSError("La señal no terminó de salir.")
    finally:
        salida.deinit()


def enviar(accion):
    codigo = armar(accion, siguiente_contador())
    preparar_radio()
    try:
        encender_transmisor()
        modular(codigo, PIN_DATOS)
    finally:
        apagar_transmisor()
    print("%-9s enviado: %08X" % (accion, codigo))
