import pytest

def pytest_addoption(parser):
    parser.addoption("--gpu", action="store_true", default=False, help="Run tests requiring GPU")

def gpu_available():
    try:
        import tensorrt
        return True
    except ImportError:
        return False

def pytest_configure(config):
    config.addinivalue_line("markers", "gpu: mark test as requiring GPU")

def pytest_collection_modifyitems(config, items):
    if config.getoption("--gpu"):
        return
    skip_gpu = pytest.mark.skip(reason="requires --gpu option to run")
    for item in items:
        if "gpu" in item.keywords:
            item.add_marker(skip_gpu)

