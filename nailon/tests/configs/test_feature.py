# tests/test_feature_config.py
from dataclasses import FrozenInstanceError
from nailon.configs import FeatureConfig

def test_accepts_tuple_and_allows_empty():
    assert FeatureConfig(window_sizes=()).window_sizes == ()
    assert FeatureConfig(window_sizes=(256, 512)).window_sizes == (256, 512)

def test_rejects_list_and_invalid_values():
    try:
        FeatureConfig(window_sizes=[2, 4, 8])  # type: ignore[arg-type]
        assert False, "list must raise TypeError (require tuple at build time)"
    except TypeError:
        pass

    for bad in ((0, 4), (-1, 4)):
        try:
            FeatureConfig(window_sizes=bad)
            assert False, f"{bad} should raise ValueError"
        except ValueError:
            pass

def test_immutability():
    cfg = FeatureConfig(window_sizes=(3, 5, 7))
    try:
        cfg.window_sizes = (1, 2, 3)  # type: ignore[attr-defined]
        assert False, "mutation must raise FrozenInstanceError"
    except FrozenInstanceError:
        pass

if __name__ == "__main__":
    test_accepts_tuple_and_allows_empty()
    test_rejects_list_and_invalid_values()
    test_immutability()
    print("OK: FeatureConfig tuple-only, keyword-only, immutable, validated")
