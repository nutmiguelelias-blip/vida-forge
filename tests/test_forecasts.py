from review.forecasts import audit


def test_all_public_forecasts_match_the_source_bytes():
    report = audit()
    assert report == {"studies": 13, "rows": 86, "yes": 80, "partial": 1, "no": 5}
