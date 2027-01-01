from shop.age_check import is_adult


def test_seventeen_is_not_adult():
    assert not is_adult(17)


def test_eighteen_is_adult():
    assert is_adult(18)
