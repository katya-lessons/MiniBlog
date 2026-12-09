import pytest


def divide(a, b):
    if b <= 0:
        raise ValueError('Нельзя делить на отрицательное число или ноль')

    return a / b

@pytest.mark.parametrize('a, b, expected', [
    [6, 2, 3],
    [6, 0.5, 12],
    [0, 10, 0]
])
def test_divide_success(a: float, b: float, expected: float):
    assert divide(a, b) == expected

@pytest.mark.parametrize('a, b', [
    [6, 0],
    [6, -2]
])
def test_divide_fail(a: float, b: float):
    with pytest.raises(ValueError):
        divide(a, b)
