import pytest

from qkd_twin.rate import (Link, h2, key_rate_bps, max_distance, optimise_mu,
                           rate_per_pulse, sweep, transmittance)


def test_the_binary_entropy_is_zero_at_the_certain_outcomes_and_one_at_a_coin_flip():
    assert h2(0.0) == 0.0
    assert h2(1.0) == 0.0
    assert h2(0.5) == 1.0
    assert h2(0.3) == pytest.approx(h2(0.7))


def test_transmittance_falls_tenfold_every_fifty_kilometres_of_standard_fibre():
    # 0.2 dB/km is 10 dB of loss over 50 km, and 10 dB is a factor of ten
    link = Link()
    assert transmittance(link, 0.0) == pytest.approx(link.eta_det)
    assert transmittance(link, 50.0) == pytest.approx(link.eta_det / 10)
    assert transmittance(link, 25.0) == pytest.approx(link.eta_det / 10 ** 0.5)


def test_the_key_rate_per_pulse_falls_with_distance_and_reaches_zero():
    link = Link()
    rates = [rate_per_pulse(link, km) for km in (0, 10, 25, 50, 100, 200)]
    assert rates[0] > 0
    assert all(later <= earlier for earlier, later in zip(rates, rates[1:]))
    assert rates[-1] == 0.0


def test_the_key_rate_in_bits_per_second_is_the_per_pulse_rate_times_the_rep_rate():
    link = Link(rep_rate_hz=1e9)
    assert key_rate_bps(link, 10.0) == pytest.approx(rate_per_pulse(link, 10.0) * 1e9)


def test_optimising_the_mean_photon_number_never_loses_to_the_configured_one():
    link = Link(mu=0.9)
    mu, rate = optimise_mu(link, 20.0)
    assert 0 < mu <= 0.99
    assert rate >= rate_per_pulse(link, 20.0)


def test_the_maximum_distance_is_positive_finite_and_falls_with_detector_loss():
    good = max_distance(Link(eta_det=0.5), step=1.0)
    poor = max_distance(Link(eta_det=0.05), step=1.0)
    assert 0 < poor < good < 1000.0


def test_a_link_that_cannot_work_is_refused_rather_than_returning_a_rate():
    with pytest.raises(ValueError):
        rate_per_pulse(Link(eta_det=0.0), 10.0)
    with pytest.raises(ValueError):
        rate_per_pulse(Link(), -1.0)


def test_the_sweep_reports_loss_that_matches_the_fibre_and_the_distance():
    link = Link(alpha_db_per_km=0.2, extra_loss_db=1.0)
    rows = sweep(link, [10.0, 20.0], optimise=False)
    assert [row["km"] for row in rows] == [10.0, 20.0]
    assert rows[0]["loss_db"] == pytest.approx(3.0)
    assert rows[1]["loss_db"] == pytest.approx(5.0)
    assert rows[0]["key_bps"] == pytest.approx(rows[0]["rate_per_pulse"] * link.rep_rate_hz)
