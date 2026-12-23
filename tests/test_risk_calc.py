import pytest
import risk_calc as rc


def test_position_size_loses_exactly_the_risk_at_the_stop():
    size = rc.position_size(1000, 1, 100_000, 98_500)
    assert size == pytest.approx(666.6667, rel=1e-4)
    loss = size * (100_000 - 98_500) / 100_000
    assert loss == pytest.approx(10.0)


def test_short_side_size_is_symmetric():
    assert rc.position_size(1000, 1, 100, 102) == pytest.approx(500)


def test_liquidation_matches_the_lesson_examples():
    # lesson 2: BTC 5x on a 40x market is about 18.75% away, SOL 10x on a 20x market about 7.5%
    assert rc.liquidation_price(100, 5, 'long', 40) == pytest.approx(81.25)
    assert rc.liquidation_price(100, 10, 'short', 20) == pytest.approx(107.5)


def test_stop_must_come_before_liquidation():
    assert rc.stop_before_liquidation(100, 98, 5, 40)
    assert not rc.stop_before_liquidation(100, 90, 20, 40)


def test_daily_stop():
    assert rc.daily_stop_hit([-10, -15, 5, -6], 1000, 3)
    assert not rc.daily_stop_hit([-10, 40], 1000, 3)


@pytest.mark.parametrize('args', [(0, 1, 100, 99), (1000, 1, 100, 100), (1000, -1, 100, 99)])
def test_bad_input_is_rejected(args):
    with pytest.raises(ValueError):
        rc.position_size(*args)


def test_leverage_above_venue_max_is_rejected():
    with pytest.raises(ValueError):
        rc.liquidation_price(100, 50, 'long', 40)
