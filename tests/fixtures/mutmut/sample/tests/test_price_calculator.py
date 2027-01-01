from shop.price_calculator import PriceCalculator


def test_nine_pieces_cost_nine_times_the_price():
    assert PriceCalculator().total(9, 2.5) == 22.5


def test_ten_pieces_get_the_discount():
    assert PriceCalculator().total(10, 2.5) == 22.5


def test_the_discount_can_be_set():
    assert PriceCalculator(0.5).total(10, 2.0) == 10.0


def test_a_total_is_rounded_to_cents():
    assert PriceCalculator().total(3, 1.111) == 3.33
