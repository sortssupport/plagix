from eval.metrics import binary_metrics, brier_score, expected_calibration_error


def test_binary_metrics():
    m = binary_metrics([1, 1, 0, 0, 1, 0], [1, 0, 0, 1, 1, 0])
    assert (m.tp, m.fp, m.tn, m.fn) == (2, 1, 2, 1)
    assert m.precision == round(2 / 3, 4) and m.recall == round(2 / 3, 4)
    assert m.false_positive_rate == round(1 / 3, 4)
    assert m.false_negative_rate == round(1 / 3, 4)


def test_degenerate_metrics_are_none_not_zero():
    m = binary_metrics([0, 0], [0, 0])
    assert m.precision is None and m.recall is None and m.f1 is None
    assert m.false_positive_rate == 0.0


def test_calibration():
    assert brier_score([1, 0], [1.0, 0.0]) == 0.0
    ece, table = expected_calibration_error([1, 0, 1, 0], [0.9, 0.1, 0.9, 0.1])
    assert ece == 0.1 and len(table) == 2
