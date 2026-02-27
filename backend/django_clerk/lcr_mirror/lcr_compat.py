from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path


@lru_cache(maxsize=1)
def _load_namespace():
    spec = find_spec("lcr")
    if spec is None or spec.origin is None:
        raise ImportError("Unable to locate installed lcr package")

    source = Path(spec.origin).read_text(encoding="utf-8")
    marker = "\nnew_lcr = API("
    if marker in source:
        source = source.split(marker, 1)[0] + "\n"

    namespace = {}
    exec(compile(source, spec.origin, "exec"), namespace, namespace)
    return namespace


def get_api_class():
    namespace = _load_namespace()
    api_class = namespace.get("API")
    if api_class is None:
        raise ImportError("Unable to load API class from lcr package")
    return api_class


LCR = get_api_class()