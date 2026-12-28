from IPython import get_ipython

from .inspector import inspect_namespace

def check_shell():
    shell = get_ipython()
    if shell is None:
        raise RuntimeError("Run this handler in an active IPython session.")
    return shell

def update_namespace(result):
    print(inspect_namespace(check_shell().user_ns))

def jupyter_register(update_namespace):
    check_shell().events.register('post_run_cell', update_namespace)
