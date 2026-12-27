# Usarlo en Home Assistant

Cómo sumar el ventilador a Home Assistant, armar el panel y usarlo en automatizaciones. Se llega acá con la ESP32 ya funcionando con ESPHome: la instalación está en el [README](../README.md#instalación-con-esphome).

## Cómo queda

<img src="../imagenes/panel-home-assistant.png" width="480" alt="Panel de Home Assistant con una tarjeta para la velocidad del ventilador y otra con cinco botones de luz: prender, apagar, noche, blanca y cálida">

Son dos tarjetas:

- **Ventilador:** el ícono prende y apaga. La barra elige una de las 6 velocidades.
- **Luz:** cinco botones en una sola tarjeta.

| Botón | Cómo deja la luz |
|---|---|
| Prender | Con el último tono y brillo que tenía |
| Apagar | Apagada |
| Noche | Cálida y tenue |
| Blanca | Blanca, con brillo alto |
| Cálida | Cálida, con brillo alto |

Blanca y Cálida tardan entre 1 y 2 segundos y pasan por otros tonos en el camino. El control no tiene un botón directo para cada tono, así que el script manda varios toques seguidos.

## 1. Agregar el dispositivo

1. Ir a **Configuración → Dispositivos y servicios → ESPHome → Añadir dispositivo**.
2. Poner la IP de la ESP32 y dejar el puerto `6053`.
3. Elegir el área.

Si la ESP32 está en la misma red que Home Assistant, puede aparecer sola en **Descubierto**.

## 2. Revisar los nombres de las entidades

Los archivos de este repositorio usan estos nombres:

| Entidad | Qué es |
|---|---|
| `fan.dormitorio_ventilador_de_techo` | Ventilador: 6 velocidades y dirección |
| `switch.dormitorio_ventilador_de_techo_luz` | Luz |
| `button.dormitorio_ventilador_de_techo_modo_noche` | Modo noche |
| `button.dormitorio_ventilador_de_techo_cambiar_color` | Cambio de tono |
| `button.dormitorio_ventilador_de_techo_corregir_estado_de_la_luz` | Corrige el estado sin transmitir |
| `sensor.dormitorio_ventilador_de_techo_ultimo_boton_del_control` | Último botón apretado en el control original |

`dormitorio` es el área y `ventilador_de_techo` el nombre del dispositivo. Si alguno es distinto, hay que reemplazarlos en los dos archivos que siguen.

El dispositivo tiene además botones para brillo, temperatura de color, viento natural, temporizadores de 2 y 4 horas y apagar todo.

## 3. Crear el script de la luz

El archivo es [`homeassistant/script.yaml`](../homeassistant/script.yaml).

**Si los scripts están en `scripts.yaml`:** pegar el contenido completo al final del archivo y recargar los scripts.

**Desde la interfaz:**

1. Ir a **Configuración → Automatizaciones y escenas → Scripts** y crear uno nuevo.
2. Cambiar al editor YAML.
3. Pegar el contenido **sin la primera línea** (`ventilador_luz:`) y con dos espacios menos de sangría.
4. Guardar y confirmar que la entidad se llame `script.ventilador_luz`.

El script corta lo que estaba haciendo si se aprieta otro botón, para que las secuencias no se mezclen.

## 4. Agregar las tarjetas

El archivo es [`homeassistant/tarjetas.yaml`](../homeassistant/tarjetas.yaml). Es una lista con dos tarjetas, para un panel de tipo **secciones**.

1. Editar el panel y elegir **Añadir tarjeta → Manual** en la sección que corresponda.
2. Pegar la primera tarjeta, sin el guion inicial y con dos espacios menos de sangría.
3. Repetir con la segunda.

Usan tarjetas incluidas en Home Assistant. No hace falta instalar nada de HACS.

## Usarlo en automatizaciones

La velocidad se indica en porcentaje. Cada nivel es un sexto:

| Velocidad | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Porcentaje | 16 | 33 | 50 | 66 | 83 | 100 |

Ejemplo: apagar el ventilador a las 8 de la mañana si quedó prendido.

```yaml
alias: Apagar el ventilador a la mañana
triggers:
  - trigger: time
    at: "08:00:00"
conditions:
  - condition: state
    entity_id: fan.dormitorio_ventilador_de_techo
    state: "on"
actions:
  - action: fan.turn_off
    target:
      entity_id: fan.dormitorio_ventilador_de_techo
```

Ejemplo: velocidad 3 y luz cálida, para usar como acciones de cualquier automatización.

```yaml
- action: fan.set_percentage
  target:
    entity_id: fan.dormitorio_ventilador_de_techo
  data:
    percentage: 50
- action: script.ventilador_luz
  data:
    modo: calida
```

Los modos del script son `prender`, `apagar`, `noche`, `blanca` y `calida`.

Home Assistant acepta estos ejemplos como válidos, pero no se dejaron funcionando en una instalación real.

## El control original sigue funcionando

La ESP32 escucha el control y actualiza Home Assistant: la velocidad, el apagado, la dirección y la luz. Si no llega a oír un toque, el panel queda desfasado hasta la próxima orden.

## Cuando la luz queda al revés

El ventilador no informa su estado y el mismo código prende y apaga la luz. Si se pierde un toque o hay un corte de energía, el panel puede mostrar lo contrario de lo real.

**Para corregirlo, mantener apretado Prender.** Da vuelta el estado en el panel sin transmitir nada. Es lo mismo que hace el botón "Corregir estado de la luz" en la página del dispositivo.
