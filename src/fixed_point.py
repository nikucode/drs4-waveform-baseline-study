"""Referencia entera para los prototipos digitales del proyecto."""

from __future__ import annotations

from collections.abc import Iterable
from typing import NamedTuple


SAMPLE_COUNT = 50
U12_MAX = 4095
SIGNAL_SAMPLE_COUNT = 128


class AmplitudeResult(NamedTuple):
    """Resultado entero del procesador de amplitud."""

    baseline: int
    amplitude: int
    peak_index: int
    peak_found: bool


def _validated_u12(samples: Iterable[int], count: int, name: str) -> tuple[int, ...]:
    try:
        values = tuple(samples)
    except TypeError as error:
        raise TypeError(f"{name} debe ser un iterable de enteros") from error
    if len(values) != count:
        raise ValueError(f"{name} requiere exactamente {count} muestras")
    for index, value in enumerate(values):
        if type(value) is not int:
            raise TypeError(f"{name}[{index}] no es un entero Python")
        if not 0 <= value <= U12_MAX:
            raise ValueError(f"{name}[{index}] está fuera de U12")
    return values


def baseline_mean_u12(samples: Iterable[int]) -> int:
    """Calcula la media U12 de 50 muestras con empates hacia arriba.

    La entrada se copia para validarla, pero sus objetos no se modifican. Solo
    se aceptan enteros Python exactos: ``bool`` y tipos numéricos implícitamente
    convertibles quedan rechazados.
    """

    values = _validated_u12(samples, SAMPLE_COUNT, "samples")
    total = sum(values)
    return (total + SAMPLE_COUNT // 2) // SAMPLE_COUNT


def waveform_amplitude_u12(
    baseline_samples: Iterable[int], signal_samples: Iterable[int]
) -> AmplitudeResult:
    """Corrige 128 muestras con el baseline U12 y conserva el primer máximo."""

    baseline_values = _validated_u12(
        baseline_samples, SAMPLE_COUNT, "baseline_samples"
    )
    signal_values = _validated_u12(
        signal_samples, SIGNAL_SAMPLE_COUNT, "signal_samples"
    )
    baseline = baseline_mean_u12(baseline_values)
    best_amplitude = 0
    best_index = 0
    peak_found = False
    for index, sample in enumerate(signal_values):
        corrected = sample - baseline
        if corrected > best_amplitude:
            best_amplitude = corrected
            best_index = index
            peak_found = True
    return AmplitudeResult(baseline, best_amplitude, best_index, peak_found)
