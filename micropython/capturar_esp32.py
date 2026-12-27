import sys
import time
from array import array

from machine import SPI, Pin, mem32

FRECUENCIA_HZ = 433940000
TOQUES = 5
ESPERA_SEGUNDOS = 40
PIN_DATOS = 27
MAXIMO_PULSOS = 2000
LIMITE_US = 1500000
SEPARACION_US = 3000
RUIDO_US = 80

TEMPORIZADOR = 0x3FF60000
spi = SPI(2, baudrate=1000000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(23), miso=Pin(19, Pin.IN, Pin.PULL_UP))
seleccion = Pin(5, Pin.OUT, value=1)
datos = Pin(PIN_DATOS, Pin.IN)
pulsos = array("i", [0] * MAXIMO_PULSOS)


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


@micropython.viper
def grabar(destino: ptr32, maximo: int, mascara: int, espera_us: int, limite_us: int) -> int:
    gpio = ptr32(0x3FF4403C)
    reloj = ptr32(0x3FF60000)
    reloj[3] = 1
    anterior = reloj[1]
    inicio = anterior
    silencio_us = 150000
    nivel = 0
    cantidad = 0
    while cantidad < maximo:
        actual = 1 if gpio[0] & mascara else 0
        reloj[3] = 1
        ahora = reloj[1]
        duracion = ahora - anterior
        if ahora - inicio > limite_us:
            break
        if actual != nivel:
            if cantidad or actual:
                if nivel:
                    destino[cantidad] = duracion
                else:
                    destino[cantidad] = 0 - duracion
                cantidad += 1
            nivel = actual
            anterior = ahora
        elif cantidad:
            if duracion > silencio_us:
                break
        elif duracion > espera_us:
            break
    return cantidad


def limpiar(crudos):
    limpios = []
    for pulso in crudos:
        if limpios and (abs(pulso) < RUIDO_US or (limpios[-1] > 0) == (pulso > 0)):
            total = abs(limpios[-1]) + abs(pulso)
            limpios[-1] = total if limpios[-1] > 0 else -total
        else:
            limpios.append(pulso)
    return limpios


def separar(limpios):
    tramas = [[]]
    for pulso in limpios:
        if pulso < -SEPARACION_US:
            tramas.append([])
        elif tramas[-1] or pulso > 0:
            tramas[-1].append(pulso)
    return [trama for trama in tramas if len(trama) >= 16]


def descifrar(trama):
    altos = trama[::2]
    medio = (min(altos) + max(altos)) // 2
    return "".join("1" if alto > medio else "0" for alto in altos)


def configurar_reloj():
    mem32[TEMPORIZADOR] = 1 << 31 | 1 << 30 | 80 << 13


def configurar_radio():
    if leer(0x42) != 0x12:
        print("El módulo no responde: revisá los cables.")
        sys.exit()
    paso = (FRECUENCIA_HZ << 19) // 32000000
    escribir(0x01, 0x08)
    escribir(0x01, 0x28)
    escribir(0x01, 0x29)
    escribir(0x06, paso >> 16 & 0xFF, paso >> 8 & 0xFF, paso & 0xFF)
    escribir(0x0C, 0x20)
    escribir(0x0D, 0x00)
    escribir(0x12, 0x01)
    escribir(0x14, 0x00)
    escribir(0x31, 0x00)
    escribir(0x40, 0x00)
    escribir(0x01, 0x2D)
    time.sleep_ms(5)


def calibrar():
    for umbral in range(0, 236, 4):
        escribir(0x15, umbral)
        time.sleep_ms(2)
        if grabar(pulsos, MAXIMO_PULSOS, 1 << PIN_DATOS, 100000, 100000) == 0:
            elegido = min(umbral + 16, 255)
            escribir(0x15, elegido)
            return elegido
    print("Hay demasiado ruido para calibrar.")
    sys.exit()


def principal():
    configurar_reloj()
    configurar_radio()
    print("1) NO toques el control, estoy midiendo el ruido...")
    print("   Umbral elegido: %d" % calibrar())
    print("2) AHORA: %d toques cortos del MISMO botón, uno cada 2 segundos." % TOQUES)
    vistos = {}
    toque = 0
    fin = time.ticks_add(time.ticks_ms(), ESPERA_SEGUNDOS * 1000)
    while toque < TOQUES and time.ticks_diff(fin, time.ticks_ms()) > 0:
        cantidad = grabar(pulsos, MAXIMO_PULSOS, 1 << PIN_DATOS, LIMITE_US, LIMITE_US)
        if cantidad < 16:
            if cantidad and max(pulsos[:cantidad]) > 20000:
                print("   Portadora continua de %d us: puede no ser OOK." % max(pulsos[:cantidad]))
            continue
        tramas = separar(limpiar(pulsos[:cantidad]))
        if not tramas:
            continue
        toque += 1
        codigos = [descifrar(trama) for trama in tramas]
        for codigo in codigos:
            vistos[codigo] = vistos.get(codigo, 0) + 1
        print("   toque %d: %d pulsos, %d tramas de %s bits" % (toque, cantidad, len(tramas), sorted(set(len(c) for c in codigos))))
        if toque == 1:
            print("   crudo:", " ".join(str(p) for p in pulsos[: min(cantidad, 160)]))
    print("3) Códigos distintos:")
    for codigo, veces in sorted(vistos.items(), key=lambda item: -item[1])[:20]:
        print("   x%-3d %3d bits %s" % (veces, len(codigo), codigo))
    escribir(0x01, 0x28)


if __name__ == "__main__":
    principal()
