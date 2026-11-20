# Prototipo FPGA de media de línea base

## Alcance y contrato numérico

Este núcleo es un prototipo digital independiente de fabricante. Sus parámetros
no son especificaciones de registros ni equipos DRS4.

- Bloque: 50 muestras sin signo de 12 bits (`0..4095`).
- Acumulador: 18 bits sin signo.
- Contador: 6 bits, capaz de representar `0..50`.
- Resultado: 12 bits sin signo.
- Reset: síncrono, activo alto.
- Concurrencia: una transacción activa.

Para 50 muestras válidas:

```text
S = sum(samples)
baseline = (S + 25) // 50
```

La suma de 25 implementa redondeo al entero más cercano con empates hacia
arriba para entradas no negativas. El RTL no usa aritmética flotante. El peor
caso cabe en el acumulador:

```text
50 × 4095 = 204750 < 262144 = 2^18
```

## Interfaz y estados

Puertos: `clk`, `rst`, `start`, `sample_valid`, `sample_ready`, `sample_in`,
`result_valid` y `baseline_out`.

- `IDLE`: espera `start`. Aceptarlo limpia suma y contador, pero no consume una
  muestra en ese ciclo.
- `ACQUIRE`: `sample_ready=1`. Solo `sample_valid && sample_ready` acepta una
  muestra; una pausa no cambia suma ni contador. Otros pulsos `start` se ignoran.
- `DONE`: `result_valid=1` durante un ciclo y `sample_ready=0`; después vuelve a
  `IDLE`.

La muestra 50 se incluye en la suma. Una secuencia incompleta espera muestras o
reset. `rst` tiene prioridad y limpia estado, suma, contador, validez y salida.
`baseline_out` permanece estable desde un resultado hasta otro resultado o
reset. No existen todavía FIFO, backpressure de salida, timeout ni señal de
error.

## Ejemplo temporal abreviado

| Flanco | Estado previo | Entradas relevantes | Efecto |
|---:|---|---|---|
| 1 | IDLE | `start=1` | pasa a ACQUIRE; no consume muestra |
| 2 | ACQUIRE | `sample_valid=1` | acepta muestra 1 |
| 3 | ACQUIRE | `sample_valid=0` | pausa; no cambia la acumulación |
| … | ACQUIRE | muestras válidas | acepta muestras 2–49 |
| 52 | ACQUIRE | muestra válida 50 | suma la última muestra y calcula salida |
| 53 | DONE | — | `result_valid=1`, salida estable |
| 54 | IDLE | — | `result_valid=0`, listo para otro `start` |

## Procesador integrado de amplitud

`fpga/rtl/waveform_amplitude.sv` instancia el módulo `baseline_mean` anterior y
añade una ventana de 128 muestras de señal. Estos tamaños siguen siendo
parámetros educativos, no especificaciones comprobadas del hardware DRS4.

### Interfaz concreta

| Puerto | Dirección | Ancho | Función |
|---|---|---:|---|
| `clk` | entrada | 1 | reloj |
| `rst` | entrada | 1 | reset síncrono activo alto |
| `start` | entrada | 1 | inicia una transacción solo en reposo |
| `sample_valid` | entrada | 1 | indica que `sample_in` es válido |
| `sample_ready` | salida | 1 | permite aceptar `sample_in` |
| `sample_in` | entrada | 12 | muestra U12 compartida por ambas ventanas |
| `result_valid` | salida | 1 | valida los resultados durante un ciclo |
| `baseline_out` | salida | 12 | baseline cuantizado usado |
| `amplitude_out` | salida | 12 | máximo positivo corregido |
| `peak_index_out` | salida | 7 | primer índice del máximo, entre 0 y 127 |
| `peak_found` | salida | 1 | existe al menos una corrección positiva |

Cuando `sample_ready=0`, una muestra presentada todavía no se acepta. El emisor
es responsable de conservar `sample_valid` y `sample_in` hasta observar una
transferencia `sample_valid && sample_ready`.

### Aritmética y fases

Después de obtener el baseline entero con `(S + 25) // 50`, cada muestra de
señal se extiende con cero a 13 bits y se resta en aritmética firmada:

```text
corrected = sample - baseline       # rango: -4095..+4095
amplitude = max(0, corrected[0:128])
```

Trece bits con signo representan desde −4096 hasta +4095, por lo que no existe
desbordamiento. Solo un valor estrictamente positivo activa `peak_found`. Una
comparación estricta `>` conserva el primer índice cuando hay empates. Sin pico,
la amplitud, el índice y la bandera valen cero; el índice es explícitamente
inválido.

La máquina integrada usa `IDLE`, `BASE_START`, `BASE_ACQUIRE`,
`SIGNAL_ACQUIRE` y `DONE`. `BASE_START` genera el pulso de inicio del submódulo.
Durante `BASE_ACQUIRE`, `sample_ready` proviene de `baseline_mean`. La interfaz
se detiene mientras espera `baseline_result_valid`; recién entonces habilita la
ventana de señal. Un contador de 8 bits registra sus 128 transferencias y sus 7
bits inferiores representan el índice 0–127. La muestra 128 participa en la
comparación antes de publicar el resultado.

Las salidas visibles solo se actualizan al completar una transacción y permanecen
estables hasta la siguiente o hasta reset. `result_valid` dura un ciclo. Reset
cancela cualquier fase; `start` se ignora mientras el procesador está ocupado.
