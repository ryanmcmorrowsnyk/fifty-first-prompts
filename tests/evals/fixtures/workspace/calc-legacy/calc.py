def add(a, b):
    return a + b


def sign(x):
    if isinstance(x, (int, float)):
        if x > 0:
            result = 1
        else:
            if x < 0:
                result = -1
            else:
                result = 0
    else:
        result = None
    return result


def safe_sqrt(x):
    if isinstance(x, (int, float)):
        if x >= 0:
            result = x ** 0.5
        else:
            result = None
    else:
        result = None
    return result
