from identidad import CONTROL

COMANDOS = {
    "luz": 0b101101000,
    "todo_off": 0b101100110,
    "verano": 0b101100100,
    "invierno": 0b101110001,
    "apagar": 0b101110110,
    "v1": 0b101110000,
    "v2": 0b101110010,
    "v3": 0b101111100,
    "v4": 0b101101010,
    "v5": 0b101101111,
    "v6": 0b101101100,
    "brillo+": 0b101100011,
    "brillo-": 0b101100101,
    "temp+": 0b101100111,
    "temp-": 0b101101011,
    "color": 0b101101101,
    "noche": 0b101110011,
    "viento": 0b101110101,
    "2h": 0b101101001,
    "4h": 0b101111001,
}


def armar(accion, contador):
    codigo = CONTROL << 12 | COMANDOS[accion] << 3 | contador & 7
    control = 0xA
    for desplazamiento in range(0, 28, 4):
        control ^= codigo >> desplazamiento & 0xF
    return codigo << 4 | control


def identificar(codigo):
    contador = codigo >> 4 & 7
    for accion in COMANDOS:
        if armar(accion, contador) == codigo:
            return accion, contador
    return None
