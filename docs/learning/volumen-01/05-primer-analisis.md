# 05. Nuestro primer análisis

## Comprende: una pequeña investigación

Imagina un instrumento que registra un pulso positivo. Estos datos son sintéticos: no proceden de un DRS4 ni de una medición real.

| Tiempo (ms) | Voltaje (mV) |
|---:|---:|
| 0 | 19 |
| 1 | 20 |
| 2 | 21 |
| 3 | 50 |
| 4 | 80 |
| 5 | 50 |
| 6 | 20 |

Antes del pulso observamos tres valores cercanos a 20 mV. Podemos usar ese nivel como una primera estimación de referencia, llamada **línea base**.

## Explora: interpreta los registros

**Ejemplo resuelto.** El máximo registrado es 80 mV a los 4 ms. La amplitud estimada respecto de 20 mV es 80 − 20 = 60 mV.

**Propuesta:** si estimáramos la referencia como 25 mV, ¿qué amplitud obtendríamos? ¿Cambiarían los datos originales?

**Solución.** 80 − 25 = 55 mV. Los datos permanecen iguales; cambia nuestra estimación.

## Investiga: qué sabemos y qué no

Conocemos los valores registrados y una estimación del nivel previo al pulso. No conocemos el máximo real entre registros, la incertidumbre completa ni el fenómeno que originó la señal. Una estimación no equivale a una verdad exacta.

**Propuesta:** explica con tus palabras qué información proporciona el gráfico y qué información falta. Puedes regresar a cualquier sección.

## Nuevos caminos

En el Volumen II estudiaremos cómo elegir los instantes de observación, transformar voltajes en números y estimar la línea base. Conoceremos DRS4 y sus límites sin confundir datos sintéticos con mediciones físicas.

Aprender antes que memorizar. Explorar por curiosidad.
