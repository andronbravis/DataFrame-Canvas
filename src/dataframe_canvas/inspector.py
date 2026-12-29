import narwhals as nw
from narwhals.exceptions import DuplicateError

import pandas as pd
import pyarrow as pa
import polars as pl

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

                snapshots[object_id]['columns'] = _extract_columns(value, library)

                preview = value.head(10)

                for row in preview.itertuples(index=False, name=None):
                    snapshots[object_id]['preview'].append(list(row))

                snapshots[object_id]['index'] = preview.index.tolist()

            elif isinstance(value, pa.Table):
                library = 'pyarrow'
                snapshots[object_id] = _create_snapshot(name, value.shape, library)

                snapshots[object_id]['columns'] = _extract_columns(value, library)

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

        snapshots[object_id]['columns'] = _extract_columns(value, library)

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


def _extract_columns(value: pd.DataFrame | pl.DataFrame | pa.Table, library: str) -> list:
    if library in {'pandas', 'polars'}:
        columns = value.columns
        dtypes = value.dtypes
    else:
        columns = value.column_names
        dtypes = value.schema.types

    return [(column, str(dtype)) for column, dtype in zip(columns, dtypes)]
