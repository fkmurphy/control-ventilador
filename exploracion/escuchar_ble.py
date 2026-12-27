"""Compara los anuncios Bluetooth en reposo con los que aparecen al apretar un botón."""
import argparse
import asyncio
from collections import Counter

from bleak import BleakScanner


def contenido(adv):
    partes = [f"fabricante {k:04X}: {v.hex()}" for k, v in sorted(adv.manufacturer_data.items())]
    partes += [f"servicio {k}: {v.hex()}" for k, v in sorted(adv.service_data.items())]
    if adv.service_uuids:
        cortos = [u[4:8] if u.endswith("-0000-1000-8000-00805f9b34fb") else u for u in adv.service_uuids]
        partes.append(f"uuids({len(cortos)}): {' '.join(cortos)}")
    if adv.local_name:
        partes.append(f"nombre: {adv.local_name}")
    return " | ".join(partes)


async def escuchar(segundos):
    vistos, señal, equipos = Counter(), {}, set()

    def anotar(equipo, adv):
        equipos.add(equipo.address)
        clave = (equipo.address, contenido(adv))
        vistos[clave] += 1
        señal[clave] = max(señal.get(clave, -999), adv.rssi)

    async with BleakScanner(anotar):
        await asyncio.sleep(segundos)
    return vistos, señal, equipos


async def main():
    args = argparse.ArgumentParser()
    args.add_argument("--reposo", type=int, default=15)
    args.add_argument("--botones", type=int, default=15)
    args = args.parse_args()

    print(f"1) NO toques el control durante {args.reposo} segundos...", flush=True)
    antes, _, equipos_antes = await escuchar(args.reposo)
    print(f"   {len(equipos_antes)} equipos cerca, {sum(antes.values())} mensajes.", flush=True)
    print(f"2) AHORA apretá el mismo botón una y otra vez, pegado a la Mac ({args.botones} s)...", flush=True)
    durante, señal, _ = await escuchar(args.botones)

    nuevos = [c for c in durante if c not in antes]
    nuevos.sort(key=lambda c: (c[0] in equipos_antes, -señal[c]))
    print(f"3) {len(nuevos)} mensajes que no estaban en reposo. Los más fuertes primero:")
    for equipo, texto in nuevos[:25]:
        marca = "equipo ya visto" if equipo in equipos_antes else "EQUIPO NUEVO"
        clave = (equipo, texto)
        print(f"   {señal[clave]:>4} dBm x{durante[clave]:<3} {marca:<15} {equipo[:8]} {texto or '(vacío)'}")


asyncio.run(main())
