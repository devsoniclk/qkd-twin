import unittest

from qkd_twin.rate import (Link, h2, key_rate_bps, max_distance, optimise_mu,
                           rate_per_pulse, sweep, transmittance)


class RateTests(unittest.TestCase):
    def test_the_binary_entropy_is_zero_at_the_certain_outcomes_and_one_at_a_coin_flip(self):
        self.assertEqual(h2(0.0), 0.0)
        self.assertEqual(h2(1.0), 0.0)
        self.assertEqual(h2(0.5), 1.0)
        self.assertAlmostEqual(h2(0.3), h2(0.7))

    def test_transmittance_falls_tenfold_every_fifty_kilometres_of_standard_fibre(self):
        # 0.2 dB/km is 10 dB of loss over 50 km, and 10 dB is a factor of ten
        link = Link()
        self.assertAlmostEqual(transmittance(link, 0.0), link.eta_det)
        self.assertAlmostEqual(transmittance(link, 50.0), link.eta_det / 10)
        self.assertAlmostEqual(transmittance(link, 25.0), link.eta_det / 10 ** 0.5)

    def test_the_key_rate_per_pulse_falls_with_distance_and_reaches_zero(self):
        link = Link()
        rates = [rate_per_pulse(link, km) for km in (0, 10, 25, 50, 100, 200)]
        self.assertGreater(rates[0], 0)
        for earlier, later in zip(rates, rates[1:]):
            self.assertLessEqual(later, earlier)
        self.assertEqual(rates[-1], 0.0)

    def test_the_key_rate_in_bits_per_second_is_the_per_pulse_rate_times_the_rep_rate(self):
        link = Link(rep_rate_hz=1e9)
        self.assertAlmostEqual(key_rate_bps(link, 10.0), rate_per_pulse(link, 10.0) * 1e9)

    def test_optimising_the_mean_photon_number_never_loses_to_the_configured_one(self):
        link = Link(mu=0.9)
        mu, rate = optimise_mu(link, 20.0)
        self.assertGreater(mu, 0)
        self.assertLessEqual(mu, 0.99)
        self.assertGreaterEqual(rate, rate_per_pulse(link, 20.0))

    def test_the_maximum_distance_is_positive_finite_and_falls_with_detector_loss(self):
        good = max_distance(Link(eta_det=0.5), step=1.0)
        poor = max_distance(Link(eta_det=0.05), step=1.0)
        self.assertGreater(poor, 0)
        self.assertLess(poor, good)
        self.assertLess(good, 1000.0)

    def test_a_link_that_cannot_work_is_refused_rather_than_returning_a_rate(self):
        with self.assertRaises(ValueError):
            rate_per_pulse(Link(eta_det=0.0), 10.0)
        with self.assertRaises(ValueError):
            rate_per_pulse(Link(), -1.0)

    def test_the_sweep_reports_loss_that_matches_the_fibre_and_the_distance(self):
        link = Link(alpha_db_per_km=0.2, extra_loss_db=1.0)
        rows = sweep(link, [10.0, 20.0], optimise=False)
        self.assertEqual([row["km"] for row in rows], [10.0, 20.0])
        self.assertAlmostEqual(rows[0]["loss_db"], 3.0)
        self.assertAlmostEqual(rows[1]["loss_db"], 5.0)
        self.assertAlmostEqual(rows[0]["key_bps"], rows[0]["rate_per_pulse"] * link.rep_rate_hz)


if __name__ == "__main__":
    unittest.main()
