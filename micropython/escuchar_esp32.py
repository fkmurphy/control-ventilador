import time

import capturar_esp32 as captura
from comandos import identificar

ESPERA_US = 1000000
LIMITE_US = 400000
REPETIDO_MS = 1000


def recibir():
    cantidad = captura.grabar(captura.pulsos, captura.MAXIMO_PULSOS, 1 << captura.PIN_DATOS, ESPERA_US, ESPERA_US + LIMITE_US)
    if cantidad < 16:
        return []
    tramas = captura.separar(captura.limpiar(captura.pulsos[:cantidad]))
    codigos = [int(captura.descifrar(trama)[:32], 2) for trama in tramas if len(trama) in (65, 66)]
    return [codigo for indice, codigo in enumerate(codigos) if codigo not in codigos[:indice]]


def escuchar(avisar):
    ultimo = None
    visto = time.ticks_ms()
    while True:
        for codigo in recibir():
            ahora = time.ticks_ms()
            repetido = codigo == ultimo and time.ticks_diff(ahora, visto) < REPETIDO_MS
            ultimo, visto = codigo, ahora
            accion = identificar(codigo)
            if accion and not repetido:
                avisar(*accion)


def principal():
    captura.configurar_reloj()
    captura.configurar_radio()
    print("NO toques el control, estoy midiendo el ruido...")
    captura.calibrar()
    print("Escuchando. Usá el control original; para salir, Ctrl+C.")
    escuchar(lambda accion, contador: print("control original -> %-9s (contador %d)" % (accion, contador)))
