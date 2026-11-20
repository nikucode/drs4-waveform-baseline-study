"""Verificación reproducible Python–RTL del estimador de línea base."""

from __future__ import annotations

import math
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from src.fixed_point import AmplitudeResult, baseline_mean_u12, waveform_amplitude_u12
from src.synthetic import baseline_region


ROOT = Path(__file__).resolve().parents[1]
RTL = ROOT / "fpga" / "rtl" / "baseline_mean.sv"
TESTBENCH = ROOT / "fpga" / "tb" / "tb_baseline_mean.sv"
AMPLITUDE_RTL = ROOT / "fpga" / "rtl" / "waveform_amplitude.sv"
AMPLITUDE_TESTBENCH = ROOT / "fpga" / "tb" / "tb_waveform_amplitude.sv"


def voltage_to_u12(value: float, *, full_scale: float = 1.0) -> int:
    """Cuantiza explícitamente voltios en [0, full_scale] a códigos U12."""

    if not math.isfinite(value) or not math.isfinite(full_scale) or full_scale <= 0:
        raise ValueError("valor y escala deben ser finitos; la escala debe ser positiva")
    normalized = min(max(value / full_scale, 0.0), 1.0)
    return int(normalized * 4095 + 0.5)


def build_vectors() -> list[list[int]]:
    """Combina casos manuales, pseudoaleatorios y regiones sintéticas."""

    vectors = [
        [0] * 50,
        [4095] * 50,
        [1729] * 50,
        [1] * 24 + [0] * 26,
        [1] * 25 + [0] * 25,
        [1] * 26 + [0] * 24,
        list(range(50)),
    ]
    rng = random.Random(20261120)
    vectors.extend([[rng.randrange(4096) for _ in range(50)] for _ in range(64)])
    for index in range(8):
        volts = baseline_region(
            baseline=(0.2, 0.5, 0.8, 0.95)[index % 4],
            noise_sigma=0.01 + 0.005 * (index % 2),
            seed=7000 + index,
        )
        vectors.append([voltage_to_u12(value) for value in volts])
    return vectors


def build_amplitude_vectors() -> list[tuple[list[int], list[int]]]:
    """Crea casos manuales, aleatorios y sintéticos para el diseño integrado."""

    def signal(value: int) -> list[int]:
        return [value] * 128

    positive = signal(900)
    positive[17] = 1234
    repeated = signal(1000)
    repeated[3] = repeated[91] = 1400
    first = signal(100)
    first[0] = 200
    last = signal(100)
    last[127] = 250
    rounded = signal(1)
    rounded[8] = 2
    interior = signal(2000)
    interior[64] = 4095
    vectors = [
        ([1000] * 50, signal(1000)),
        ([1000] * 50, signal(999)),
        ([1000] * 50, positive),
        ([1000] * 50, repeated),
        ([100] * 50, first),
        ([100] * 50, last),
        ([0] * 50, signal(4095)),
        ([4095] * 50, signal(0)),
        ([1] * 25 + [0] * 25, rounded),
        ([2000] * 50, interior),
    ]
    rng = random.Random(20261123)
    for _ in range(64):
        vectors.append(
            (
                [rng.randrange(4096) for _ in range(50)],
                [rng.randrange(4096) for _ in range(128)],
            )
        )
    for index in range(6):
        level = (0.2, 0.5, 0.8)[index % 3]
        baseline_volts = baseline_region(
            baseline=level, noise_sigma=0.01, seed=8000 + index
        )
        signal_volts = baseline_region(
            baseline=level,
            samples=128,
            noise_sigma=0.01,
            seed=9000 + index,
        )
        signal_volts[(19 * index + 7) % 128] += 0.1
        vectors.append(
            (
                [voltage_to_u12(value) for value in baseline_volts],
                [voltage_to_u12(value) for value in signal_volts],
            )
        )
    return vectors


def compare_results(expected: list[object], actual: list[object]) -> list[tuple[int, object | None, object | None]]:
    """Devuelve discrepancias, incluyendo resultados ausentes o adicionales."""

    differences = []
    for index in range(max(len(expected), len(actual))):
        reference = expected[index] if index < len(expected) else None
        observed = actual[index] if index < len(actual) else None
        if reference != observed:
            differences.append((index, reference, observed))
    return differences


def run_numeric_tests() -> bool:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "tests.test_fixed_point",
            "tests.test_waveform_amplitude",
            "-q",
        ],
        cwd=ROOT,
        check=False,
    )
    return result.returncode == 0


def run_cross_verification(vectors: list[list[int]]) -> tuple[str, int, int]:
    iverilog = shutil.which("iverilog")
    vvp = shutil.which("vvp")
    if not iverilog or not vvp:
        print("BLOCKED: RTL simulation unavailable")
        return "BLOCKED", 0, 0

    expected = [baseline_mean_u12(vector) for vector in vectors]
    with tempfile.TemporaryDirectory(prefix="drs4_fpga_verify_") as directory:
        temporary = Path(directory)
        vector_file = temporary / "vectors.txt"
        output_file = temporary / "rtl_results.txt"
        executable = temporary / "tb.out"
        vector_file.write_text(
            "".join(
                " ".join(map(str, [reference, *vector])) + "\n"
                for reference, vector in zip(expected, vectors)
            ),
            encoding="utf-8",
        )
        compile_result = subprocess.run(
            [iverilog, "-g2012", "-s", "tb_baseline_mean", "-o", str(executable), str(RTL), str(TESTBENCH)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if compile_result.returncode:
            print(compile_result.stderr, file=sys.stderr)
            return "FAIL", 0, len(vectors)
        simulation = subprocess.run(
            [vvp, str(executable), f"+VECTORS={vector_file}", f"+OUTPUT={output_file}"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if simulation.returncode:
            print(simulation.stdout, file=sys.stderr)
            print(simulation.stderr, file=sys.stderr)
            return "FAIL", 0, len(vectors)
        actual = [int(line) for line in output_file.read_text().splitlines()]
        differences = compare_results(expected, actual)
        if differences:
            print(f"FAIL: {len(differences)} discrepancias; primeras: {differences[:5]}")
            return "FAIL", len(vectors), len(differences)
    print(f"PASS: {len(vectors)} bloques Python–RTL; 0 discrepancias")
    return "PASS", len(vectors), 0


def run_amplitude_cross_verification(
    vectors: list[tuple[list[int], list[int]]],
) -> tuple[str, int, int]:
    """Compara las cuatro salidas emitidas por el procesador RTL."""

    iverilog = shutil.which("iverilog")
    vvp = shutil.which("vvp")
    if not iverilog or not vvp:
        print("BLOCKED: integrated RTL simulation unavailable")
        return "BLOCKED", 0, 0

    expected = [waveform_amplitude_u12(*vector) for vector in vectors]
    with tempfile.TemporaryDirectory(prefix="drs4_fpga_amplitude_") as directory:
        temporary = Path(directory)
        vector_file = temporary / "vectors.txt"
        output_file = temporary / "rtl_results.txt"
        executable = temporary / "tb.out"
        vector_file.write_text(
            "".join(
                " ".join(
                    map(
                        str,
                        [
                            result.baseline,
                            result.amplitude,
                            result.peak_index,
                            int(result.peak_found),
                            *baseline,
                            *signal,
                        ],
                    )
                )
                + "\n"
                for result, (baseline, signal) in zip(expected, vectors)
            ),
            encoding="utf-8",
        )
        compile_result = subprocess.run(
            [
                iverilog,
                "-g2012",
                "-s",
                "tb_waveform_amplitude",
                "-o",
                str(executable),
                str(RTL),
                str(AMPLITUDE_RTL),
                str(AMPLITUDE_TESTBENCH),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if compile_result.returncode:
            print(compile_result.stderr, file=sys.stderr)
            return "FAIL", 0, len(vectors)
        simulation = subprocess.run(
            [
                vvp,
                str(executable),
                f"+VECTORS={vector_file}",
                f"+OUTPUT={output_file}",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if simulation.returncode:
            print(simulation.stdout, file=sys.stderr)
            print(simulation.stderr, file=sys.stderr)
            return "FAIL", 0, len(vectors)
        actual = []
        for line in output_file.read_text().splitlines():
            baseline, amplitude, peak_index, peak_found = map(int, line.split())
            actual.append(
                AmplitudeResult(
                    baseline, amplitude, peak_index, bool(peak_found)
                )
            )
        differences = compare_results(expected, actual)
        if differences:
            print(
                f"FAIL: {len(differences)} discrepancias integradas; "
                f"primeras: {differences[:5]}"
            )
            return "FAIL", len(vectors), len(differences)
    print(
        f"PASS: {len(vectors)} bloques de amplitud Python–RTL; "
        "0 discrepancias"
    )
    return "PASS", len(vectors), 0


def run_synthesis() -> str:
    yosys = shutil.which("yosys")
    if not yosys:
        print("NOT RUN: Yosys unavailable")
        return "NOT RUN"
    script = (
        f"read_verilog -sv {RTL} {AMPLITUDE_RTL}; "
        "hierarchy -check -top waveform_amplitude; proc; opt; check; stat"
    )
    result = subprocess.run(
        [yosys, "-q", "-p", script], cwd=ROOT, text=True,
        capture_output=True, check=False,
    )
    if result.returncode:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        print("FAIL: synthesis")
        return "FAIL"
    print(result.stdout)
    print("PASS: generic integrated Yosys synthesis")
    return "PASS"


def main() -> int:
    if not run_numeric_tests():
        print("FAIL: Python numeric tests")
        return 1
    print("PASS: Python numeric tests")

    # Control negativo aislado del comparador, sin modificar el RTL.
    if compare_results([7], [8]) != [(0, 7, 8)]:
        print("FAIL: negative comparison control")
        return 1
    print("PASS: negative comparison control detected an injected mismatch")

    injected = AmplitudeResult(10, 4, 2, True)
    altered = AmplitudeResult(10, 5, 2, True)
    if compare_results([injected], [altered]) != [(0, injected, altered)]:
        print("FAIL: integrated negative comparison control")
        return 1
    print("PASS: integrated negative control detected an altered amplitude")

    vectors = build_vectors()
    simulation, checked, discrepancies = run_cross_verification(vectors)
    amplitude_vectors = build_amplitude_vectors()
    amplitude_simulation, amplitude_checked, amplitude_discrepancies = (
        run_amplitude_cross_verification(amplitude_vectors)
    )
    synthesis = run_synthesis()
    print(
        f"SUMMARY: baseline_vectors={len(vectors)} baseline_checked={checked} "
        f"baseline_discrepancies={discrepancies} "
        f"amplitude_vectors={len(amplitude_vectors)} "
        f"amplitude_checked={amplitude_checked} "
        f"amplitude_discrepancies={amplitude_discrepancies} "
        f"baseline_simulation={simulation} "
        f"amplitude_simulation={amplitude_simulation} synthesis={synthesis}"
    )
    if "FAIL" in (simulation, amplitude_simulation, synthesis):
        return 1
    if "BLOCKED" in (simulation, amplitude_simulation):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
