import narwhals as nw
from narwhals.exceptions import DuplicateError

import pandas as pd
import pyarrow as pa

SUPPORTED_LIBRARIES = {'pandas', 'polars', 'pyarrow'}


def inspect_namespace(namespace: dict) -> list:
    snapshots = dict()

    for name, value in namespace.items():
        object_id = id(value)

        if object_id in snapshots:
            snapshots[object_id]['names'].append(name)
            continue

        try:
            wrapper = nw.from_native(value, eager_only=True, pass_through=True)
        except DuplicateError:
            if isinstance(value, pd.DataFrame):
                library = 'pandas'
                snapshots[object_id] = _create_snapshot(name, value.shape, library)

                for column, dtype in value.dtypes.items():
                    snapshots[object_id]['columns'].append((column, str(dtype)))

                preview = value.head(10)

                for row in preview.itertuples(index=False, name=None):
                    snapshots[object_id]['preview'].append(list(row))

                snapshots[object_id]['index'] = preview.index.tolist()

            elif isinstance(value, pa.Table):
                library = 'pyarrow'
                snapshots[object_id] = _create_snapshot(name, value.shape, library)

                for field in value.schema:
                    snapshots[object_id]['columns'].append((field.name, str(field.type)))

                preview = value.slice(length=10)

                column_values = []

                for column in preview.columns:
                    column_values.append(column.to_pylist())

                for row in zip(*column_values):
                    snapshots[object_id]['preview'].append(list(row))

            continue

        if not isinstance(wrapper, nw.DataFrame):
            continue

        library = wrapper.implementation.value

        if library not in SUPPORTED_LIBRARIES:
            continue

        snapshots[object_id] = _create_snapshot(name, wrapper.shape, library)

        for column, dtype in wrapper.schema.items():
            snapshots[object_id]['columns'].append((column, str(dtype)))

        preview = wrapper.head(10)

        for row in preview.rows():
            snapshots[object_id]['preview'].append(list(row))

        index = nw.maybe_get_index(preview)

        if index is not None:
            snapshots[object_id]['index'] = list(index)

    return list(snapshots.values())


def _create_snapshot(name: str, shape: tuple, library: str) -> dict:
    return {
        'names': [name],
        'shape': shape,
        'columns': [],
        'preview': [],
        'index': None,
        'library': library
    }
