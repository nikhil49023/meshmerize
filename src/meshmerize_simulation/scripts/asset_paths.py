"""Resolve package assets in both source and installed workspaces."""
from pathlib import Path


def package_root(package_name):
    source_root = Path(__file__).resolve().parents[1]
    candidate = source_root if source_root.name == package_name else source_root.parent / package_name
    if (candidate / 'package.xml').is_file() and (candidate / 'models').is_dir():
        return candidate
    from ament_index_python.packages import get_package_share_directory
    return Path(get_package_share_directory(package_name))


def report_directory():
    simulation = package_root('meshmerize_simulation')
    workspace = simulation.parent.parent if simulation.parent.name == 'src' else Path.cwd()
    return workspace / 'reports' / 'simulation'
