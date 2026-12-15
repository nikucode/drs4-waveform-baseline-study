# 03. Descubrir las señales eléctricas

## Comprende: ¿cómo puede la electricidad contar una historia?

Un micrófono transforma variaciones de presión del aire en una señal eléctrica, directamente o mediante circuitos asociados. Un sensor permite obtener información sobre una magnitud física.

El **voltaje** es una diferencia de potencial eléctrico: expresa una diferencia de energía potencial eléctrica por unidad de carga. Se mide en volts (V). Siempre se mide entre dos puntos; uno puede elegirse como referencia.

Una **señal** representa información mediante una magnitud que puede variar. Aquí estudiaremos el voltaje en función del tiempo.

| Tiempo (ms) | Voltaje (mV) |
|---:|---:|
| 0 | 20 |
| 1 | 20 |
| 2 | 50 |
| 3 | 80 |
| 4 | 50 |
| 5 | 20 |

Estos valores son sintéticos. El milivolt (mV) equivale a 0,001 V. La tabla representa una señal que sube y vuelve a su nivel inicial. No identifica por sí sola qué fenómeno la produjo.

## Explora: leer una señal

**Ejemplo resuelto.** En la tabla, el máximo registrado es 80 mV = 0,080 V, en el instante 3 ms. El nivel inicial es 20 mV. El máximo supera ese nivel en 80 − 20 = 60 mV.

**Desafío opcional.** ¿Cuál es el voltaje registrado a los 4 ms? ¿Es posible afirmar que el máximo real ocurrió exactamente a los 3 ms?

**Solución.** 50 mV. No: el máximo registrado ocurre a los 3 ms, pero entre registros podría haber un valor superior.

## Investiga (opcional): del fenómeno a la señal

La **transducción** transforma información de una magnitud física en otra forma medible. La relación entre entrada y salida depende del sensor, su calibración y las condiciones de funcionamiento. Por eso un voltaje no equivale automáticamente a una presión, energía o intensidad física.

**Conecta (opcional).** [Circuit Bending, volumen I](https://nikucode.github.io/circuitbending-con-objetos-reciclados/volumen-01/main.pdf), capítulo «¿Qué está circulando?», amplía los fundamentos eléctricos. No requiere consultar ese documento para continuar.
