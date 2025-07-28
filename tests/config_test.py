from source.config.debug import is_test


def test_is_test():
    """Test if the environment is set for testing."""
    assert is_test() is True
