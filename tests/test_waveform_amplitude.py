import unittest

from src.fixed_point import AmplitudeResult, waveform_amplitude_u12


class TestWaveformAmplitudeU12(unittest.TestCase):
    def test_equal_and_lower_signal_have_no_positive_peak(self):
        self.assertEqual(
            waveform_amplitude_u12([1000] * 50, [1000] * 128),
            AmplitudeResult(1000, 0, 0, False),
        )
        self.assertEqual(
            waveform_amplitude_u12([1000] * 50, [999] * 128),
            AmplitudeResult(1000, 0, 0, False),
        )

    def test_positive_peak_and_signed_correction(self):
        signal = [900] * 128
        signal[17] = 1234
        self.assertEqual(
            waveform_amplitude_u12([1000] * 50, signal),
            AmplitudeResult(1000, 234, 17, True),
        )

    def test_repeated_maximum_keeps_first_index(self):
        signal = [1000] * 128
        signal[3] = signal[91] = 1400
        self.assertEqual(
            waveform_amplitude_u12([1000] * 50, signal),
            AmplitudeResult(1000, 400, 3, True),
        )

    def test_peak_can_be_first_or_last(self):
        first = [100] * 128
        first[0] = 200
        last = [100] * 128
        last[127] = 250
        self.assertEqual(
            waveform_amplitude_u12([100] * 50, first),
            AmplitudeResult(100, 100, 0, True),
        )
        self.assertEqual(
            waveform_amplitude_u12([100] * 50, last),
            AmplitudeResult(100, 150, 127, True),
        )

    def test_u12_extremes(self):
        self.assertEqual(
            waveform_amplitude_u12([0] * 50, [4095] * 128),
            AmplitudeResult(0, 4095, 0, True),
        )
        self.assertEqual(
            waveform_amplitude_u12([4095] * 50, [0] * 128),
            AmplitudeResult(4095, 0, 0, False),
        )

    def test_quantized_baseline_rounding_is_reused(self):
        baseline = [1] * 25 + [0] * 25  # media exacta 0,5 -> 1
        signal = [1] * 128
        signal[8] = 2
        self.assertEqual(
            waveform_amplitude_u12(baseline, signal),
            AmplitudeResult(1, 1, 8, True),
        )

    def test_invalid_lengths_types_and_ranges(self):
        with self.assertRaises(ValueError):
            waveform_amplitude_u12([0] * 49, [0] * 128)
        with self.assertRaises(ValueError):
            waveform_amplitude_u12([0] * 50, [0] * 127)
        for invalid in (True, 1.0, -1, 4096):
            baseline = [0] * 50
            baseline[0] = invalid
            with self.subTest(invalid=invalid):
                with self.assertRaises((TypeError, ValueError)):
                    waveform_amplitude_u12(baseline, [0] * 128)

    def test_inputs_are_not_modified_and_result_is_deterministic(self):
        baseline = list(range(50))
        signal = [25] * 128
        before = (baseline.copy(), signal.copy())
        first = waveform_amplitude_u12(baseline, signal)
        second = waveform_amplitude_u12(baseline, signal)
        self.assertEqual(first, AmplitudeResult(25, 0, 0, False))
        self.assertEqual(first, second)
        self.assertEqual((baseline, signal), before)


if __name__ == "__main__":
    unittest.main()
