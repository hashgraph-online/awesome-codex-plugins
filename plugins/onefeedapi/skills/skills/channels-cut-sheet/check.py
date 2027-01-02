"""Verify a rough cut using integer millisecond intervals only."""
def merge(intervals):
    result = []
    for start, end in sorted(intervals):
        if type(start) is not int or type(end) is not int or not 0 <= start < end:
            raise ValueError("Check the original segment and units")
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(end, result[-1][1]))
        else:
            result.append((start, end))
    return result


if __name__ == "__main__":
    cuts = merge([(9000, 11000), (1000, 4000), (3500, 6200)])
    assert cuts == [(1000, 6200), (9000, 11000)]
    assert merge([(0, 20), (3, 10), (20, 30)]) == [(0, 30)]
    assert merge([]) == []
    for mistake in [(-1, 3), (4, 3), (1, 1), (0, 3.5)]:
        try:
            merge([mistake])
        except ValueError:
            continue
        raise AssertionError(mistake)
    runtime = sum(end - start for start, end in cuts)
    assert runtime == 7200 and 8000 - runtime == 800
    print(runtime, "ms selected,", 8000 - runtime, "ms left")
