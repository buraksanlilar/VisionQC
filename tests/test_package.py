import visionqc


def test_package_exposes_version():
    assert isinstance(visionqc.__version__, str)
    assert visionqc.__version__
