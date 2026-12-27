# Control de ventilador de techo con ESP32 y 433 MHz

Maneja un ventilador de techo Codini desde Home Assistant con una ESP32 y un módulo de radio SX1278. No hay que abrir el ventilador, y el control remoto original sigue funcionando.

La ESP32 hace dos cosas:

- **Transmite** los mismos mensajes que el control remoto.
- **Escucha** el control remoto, para que Home Assistant siga lo que se hace con él.

```text
Home Assistant ──WiFi──> ESP32 ──SPI──> SX1278 ──433,92 MHz──> ventilador
                                          ▲
control remoto ─────────433,92 MHz────────┘
```

## Estado

Funciona con un Codini VIATB42DIB / VIATB42DIN, cuyo control dice `XM-7508` y lleva un chip `DHS16RF`. Otros ventiladores con ese chip pueden usar el mismo formato, pero no se probó.

<img src="imagenes/placa-del-control.jpg" width="320" alt="Placa del control remoto, con el chip DHS16RF y el cristal de 13,560 MHz al lado">

La placa del control. El cristal de 13,560 MHz, al lado del chip, da la pista de la frecuencia: 13,56 × 32 = 433,92.

| Parte | Probado con el ventilador |
|---|---|
| Prender y apagar la luz, velocidades, apagado | Sí |
| Modo noche y cambio de color | Sí |
| Dirección, viento natural, temporizadores | No |
| Recepción del control original | Sí, con las herramientas de MicroPython |
| Transmisión sin DIO2 (`--paquete`) | No, sólo con un módulo simulado |

## Materiales

- Una ESP32 común (se usó una ESP32-D0WDQ6 de 4 MB).
- Un módulo SX1278 de **433 MHz** con antena (se usó un XL1278-SMT). Un SX1262 no sirve: no transmite en OOK.
- Una fuente USB de 5 V y 1 A.

<img src="imagenes/modulo-sx1278.jpg" width="320" alt="Módulo XL1278-SMT visto desde atrás, con los nombres de los pines, los cables soldados y la antena de resorte">

El módulo XL1278-SMT, con los nombres de los pines y la antena de resorte. En esta foto no todos los pines tienen cable: la conexión completa está en la tabla que sigue.

## Conexión

| SX1278 | ESP32 |
|---|---|
| `VCC` | `3V3`. **Nunca 5 V** |
| `GND` | `GND` |
| `SCK` (en algunos módulos dice `SLC`) | `GPIO18` |
| `MISO` | `GPIO19` |
| `MOSI` | `GPIO23` |
| `NSS` | `GPIO5` |
| `RES` | `GPIO26` |
| `DIO2` | `GPIO27` |

`DIO0`, `DIO1` y `DIO3` quedan sin conectar. No hay que transmitir sin la antena puesta: puede dañar el módulo.

Si se reemplaza la antena del módulo, un cable recto de 17,3 cm es un cuarto de onda en 433,92 MHz.

## Instalación con ESPHome

1. Averiguar la identidad del control propio. Ver [Usarlo con otro control](#usarlo-con-otro-control).
2. Agregar a los secretos de ESPHome los valores de [`esphome/secrets.ejemplo.yaml`](esphome/secrets.ejemplo.yaml).
3. Importar [`esphome/ventilador-techo.yaml`](esphome/ventilador-techo.yaml) en ESPHome Device Builder. El área está puesta en `Dormitorio`.
4. Instalar por USB la primera vez. Las siguientes van por WiFi.
5. Agregar el dispositivo en Home Assistant. Si la ESP32 está en otra red o VLAN, no aparece sola: hay que agregarla por IP, y Home Assistant tiene que poder llegar al puerto TCP 6053.

Quedan un ventilador de 6 velocidades con dirección, una luz, un botón por cada tecla restante y un sensor con el último botón apretado en el control.

### Panel de Home Assistant

<img src="imagenes/panel-home-assistant.png" width="480" alt="Panel de Home Assistant con la velocidad del ventilador y cinco botones de luz">

La guía paso a paso está en [Usarlo en Home Assistant](docs/home-assistant.md). Los archivos son:

- [`homeassistant/script.yaml`](homeassistant/script.yaml): script `ventilador_luz`, con los modos prender, apagar, noche, blanca y cálida.
- [`homeassistant/tarjetas.yaml`](homeassistant/tarjetas.yaml): una tarjeta con la velocidad y otra con los cinco botones de luz.

Los nombres de las entidades dependen del área y del nombre del dispositivo. Hay que ajustarlos si se cambian.

El control no tiene un botón directo para cada tono. El modo noche deja siempre la luz cálida y tenue, y desde ahí cada toque de cambio de color avanza en este orden: fría, cálida, blanca. El script usa ese punto de partida.

## Formato del código

El control transmite en 433,92 MHz con OOK: prende y apaga la portadora. Cada toque manda 5 veces la misma trama de 32 bits, con el bit más alto primero.

| Elemento | Prendido | Apagado |
|---|---|---|
| Bit 0 | 260 µs | 750 µs |
| Bit 1 | 750 µs | 260 µs |
| Cierre de trama | 260 µs | 8800 µs |

Los 32 bits se reparten así:

| Bits | Contenido |
|---|---|
| 16 | Identidad del control |
| 9 | Botón |
| 3 | Contador de 0 a 7. Sube uno por toque, sin importar el botón |
| 4 | Comprobación: el XOR de los 8 dígitos hexadecimales da siempre `A` |

Ejemplo con una identidad inventada, `ABCD`:

```text
ABCDB441

1010 1011 1100 1101   101101000   100   0001
identidad ABCD        luz         4     comprobación
```

Los primeros 4 bits del botón valen `1011` en las 20 teclas. Pueden ser parte de la identidad, que entonces tendría 20 bits. Con un solo control no se puede saber, y para transmitir da lo mismo.

| Acción | Botón | Acción | Botón |
|---|---|---|---|
| `luz` | `101101000` | `v6` | `101101100` |
| `todo_off` | `101100110` | `brillo+` | `101100011` |
| `verano` | `101100100` | `brillo-` | `101100101` |
| `invierno` | `101110001` | `temp+` | `101100111` |
| `apagar` | `101110110` | `temp-` | `101101011` |
| `v1` | `101110000` | `color` | `101101101` |
| `v2` | `101110010` | `noche` | `101110011` |
| `v3` | `101111100` | `viento` | `101110101` |
| `v4` | `101101010` | `2h` | `101101001` |
| `v5` | `101101111` | `4h` | `101111001` |

## Usarlo con otro control

Las herramientas de [`micropython/`](micropython) sirven para capturar un control y probar los envíos desde la terminal. Necesitan MicroPython en la ESP32, [`uv`](https://docs.astral.sh/uv/) en la computadora y el mismo cableado. MicroPython y ESPHome no conviven: cargar uno borra el otro.

El comando `ventilador` busca la ESP32 en `/dev/cu.usbserial-*`, que es el nombre que usa macOS.

1. Comprobar el módulo y encontrar la frecuencia:

   ```bash
   uv run --no-project --with mpremote mpremote connect /dev/cu.usbserial-0001 sleep 2 run micropython/buscar_frecuencia_esp32.py
   ```

2. Capturar un botón:

   ```bash
   uv run --no-project --with mpremote mpremote connect /dev/cu.usbserial-0001 sleep 2 run micropython/capturar_esp32.py
   ```

   Muestra los bits de cada trama. Los primeros 16 son la identidad.

3. Copiar `micropython/identidad.ejemplo.py` a `micropython/identidad.py` y poner ahí la identidad. En ESPHome va en el secreto `ventilador_control_id`.

4. Instalar los programas y probar:

   ```bash
   micropython/ventilador --instalar
   micropython/ventilador luz
   micropython/ventilador escuchar
   ```

Si los bits del botón no coinciden con la tabla, `capturar_todos_esp32.py` guía la captura de las 20 teclas y guarda el resultado en `codigos.csv`:

```bash
uv run --no-project --with mpremote mpremote connect /dev/cu.usbserial-0001 sleep 2 mount micropython run micropython/capturar_todos_esp32.py
```

La carpeta [`exploracion/`](exploracion) tiene las pruebas que se usaron para descartar Bluetooth, y la búsqueda de frecuencia con una Raspberry Pi Pico 2 W.

## Limitaciones

- **El ventilador no informa su estado.** Home Assistant muestra lo último que se mandó o se escuchó.
- **La luz se puede desfasar**, porque el mismo código prende y apaga. El botón "Corregir estado de la luz" da vuelta el estado sin transmitir.
- **La radio no escucha mientras transmite**, unos 200 ms por envío.
- **Los temporizadores se cancelan** al apretar cualquier otro botón, según el manual.
- **Mantener `ALL OFF` 3 segundos desempareja el control.** Este proyecto sólo manda toques cortos.

## Seguridad

El protocolo no tiene cifrado ni autenticación. Quien conozca la identidad del control y esté al alcance puede manejar el ventilador, por eso la identidad, los códigos capturados y las claves quedan fuera del repositorio.

## Problemas frecuentes

| Síntoma | Qué revisar |
|---|---|
| El módulo responde `0xFF` en vez de `0x12` | Un cable flojo o cambiado, sobre todo `MISO`, `MOSI` o la alimentación |
| `could not enter raw repl` | La ESP32 se reinicia al abrir el puerto. Agregar `sleep 2` después de `connect` |
| `esptool` da errores de lectura | Bajar la velocidad a 230400 |
| Se envía, pero el ventilador no responde | La identidad, la antena, y que el ventilador tenga corriente |

## Aclaración

Proyecto independiente, sin relación con Codini ni respaldo de la marca. El nombre se usa sólo para indicar con qué ventilador se probó.

## Licencia

[MIT](LICENSE)
