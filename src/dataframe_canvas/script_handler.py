from runpy import run_path

from .inspector import inspect_namespace

def update_script_namespace(path):
    namespace = run_path(path)
    print(inspect_namespace(namespace))
