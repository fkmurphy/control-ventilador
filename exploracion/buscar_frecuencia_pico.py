import sys
import time

from machine import SPI, Pin

SEGUNDOS_REPOSO = 8
SEGUNDOS_BOTONES = 15
FRECUENCIAS_KHZ = list(range(401420, 402430, 100)) + list(range(433020, 434830, 100))

REG_OP_MODE = 0x01
REG_FRF = 0x06
REG_LNA = 0x0C
REG_RX_CONFIG = 0x0D
REG_RSSI = 0x11
REG_RX_BW = 0x12
REG_VERSION = 0x42
OOK_DORMIDO = 0x28
OOK_ESPERA = 0x29
OOK_RECIBIENDO = 0x2D

spi = SPI(0, baudrate=1000000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(19), miso=Pin(16, Pin.IN, Pin.PULL_UP))
seleccion = Pin(17, Pin.OUT, value=1)
reinicio = Pin(20, Pin.OUT, value=1)
led = Pin("LED", Pin.OUT, value=0)


def transferir(datos):
    respuesta = bytearray(len(datos))
    seleccion.off()
    spi.write_readinto(datos, respuesta)
    seleccion.on()
    return respuesta


def leer(registro):
    return transferir(bytes([registro & 0x7F, 0]))[1]


def escribir(registro, *valores):
    transferir(bytes([registro | 0x80]) + bytes(valores))


def sintonizar(khz):
    paso = (khz * 1000 << 19) // 32000000
    escribir(REG_OP_MODE, OOK_ESPERA)
    escribir(REG_FRF, paso >> 16 & 0xFF, paso >> 8 & 0xFF, paso & 0xFF)
    escribir(REG_OP_MODE, OOK_RECIBIENDO)
    time.sleep_us(1500)


def barrer(segundos):
    maximos = {khz: -999 for khz in FRECUENCIAS_KHZ}
    fin = time.ticks_add(time.ticks_ms(), segundos * 1000)
    while time.ticks_diff(fin, time.ticks_ms()) > 0:
        for khz in FRECUENCIAS_KHZ:
            sintonizar(khz)
            maximos[khz] = max(maximos[khz], max(-leer(REG_RSSI) / 2 for _ in range(8)))
    return maximos


reinicio.off()
time.sleep_ms(10)
reinicio.on()
time.sleep_ms(10)

version = leer(REG_VERSION)
print("0) El módulo responde 0x%02X (tiene que ser 0x12)." % version)
if version != 0x12:
    print("   No hay comunicación: revisá alimentación, GND, MISO, MOSI, SLC y NSS.")
    sys.exit()

escribir(REG_OP_MODE, 0x08)
escribir(REG_OP_MODE, OOK_DORMIDO)
escribir(REG_LNA, 0x20)
escribir(REG_RX_CONFIG, 0x00)
escribir(REG_RX_BW, 0x02)
if leer(REG_OP_MODE) != OOK_DORMIDO:
    print("   El módulo contesta pero no obedece: revisá MOSI.")
    sys.exit()

print("1) NO toques el control durante %d segundos..." % SEGUNDOS_REPOSO)
reposo = barrer(SEGUNDOS_REPOSO)
led.on()
print("2) AHORA apretá el botón de la luz una y otra vez, a unos 30 cm (%d s)..." % SEGUNDOS_BOTONES)
botones = barrer(SEGUNDOS_BOTONES)
led.off()
escribir(REG_OP_MODE, OOK_DORMIDO)

print("3) Frecuencia   reposo  botón   subió")
for khz in FRECUENCIAS_KHZ:
    subida = botones[khz] - reposo[khz]
    print("   %.2f MHz %6.1f %6.1f  %+6.1f %s" % (khz / 1000, reposo[khz], botones[khz], subida, "#" * max(0, int(subida / 3))))
