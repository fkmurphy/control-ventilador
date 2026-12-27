import time

import capturar_esp32 as captura

BOTONES = (
    "LUZ prender/apagar",
    "ALL OFF (toque corto, NO lo mantengas)",
    "F (verano)",
    "R (invierno)",
    "FAN OFF (centro)",
    "Velocidad 1",
    "Velocidad 2",
    "Velocidad 3",
    "Velocidad 4",
    "Velocidad 5",
    "Velocidad 6",
    "Brillo +",
    "Brillo -",
    "Temperatura de color +",
    "Temperatura de color -",
    "K (cambio de color)",
    "Modo noche",
    "Viento natural",
    "2H",
    "4H",
)
TOQUES = 2
SEGUNDOS_POR_BOTON = 20
ARCHIVO = "/remote/codigos.csv"


def recibir():
    cantidad = captura.grabar(captura.pulsos, captura.MAXIMO_PULSOS, 1 << captura.PIN_DATOS, 1000000, captura.LIMITE_US)
    if cantidad < 16:
        return []
    tramas = captura.separar(captura.limpiar(captura.pulsos[:cantidad]))
    return ["%08X" % int(captura.descifrar(trama)[:32], 2) for trama in tramas if len(trama) in (65, 66)]


def capturar(boton):
    codigos = {}
    fin = time.ticks_add(time.ticks_ms(), SEGUNDOS_POR_BOTON * 1000)
    while len(codigos) < TOQUES and time.ticks_diff(fin, time.ticks_ms()) > 0:
        for codigo in recibir():
            codigos[codigo] = codigos.get(codigo, 0) + 1
        for codigo in [c for c, veces in codigos.items() if veces < 2]:
            del codigos[codigo]
    return codigos


def principal():
    captura.configurar_reloj()
    captura.configurar_radio()
    print("NO toques el control, estoy midiendo el ruido...")
    captura.calibrar()
    print("Para cada botón: %d toques cortos, con 1 segundo entre uno y otro.\n" % TOQUES)
    resultados = []
    for numero, boton in enumerate(BOTONES, 1):
        print("%2d/%d  %s" % (numero, len(BOTONES), boton))
        codigos = capturar(boton)
        print("        %s" % (" ".join(sorted(codigos)) if codigos else "nada, sigo con el próximo"))
        resultados += [(boton, codigo, veces) for codigo, veces in sorted(codigos.items())]
        with open(ARCHIVO, "w") as archivo:
            archivo.write("boton;codigo;repeticiones\n")
            for resultado in resultados:
                archivo.write("%s;%s;%d\n" % resultado)
        time.sleep_ms(700)
    captura.escribir(0x01, 0x28)
    print("\nListo: %d códigos guardados en codigos.csv" % len(resultados))


if __name__ == "__main__":
    principal()
