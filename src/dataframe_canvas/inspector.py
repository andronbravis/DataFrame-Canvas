import narwhals as nw

SUPPORTED_LIBRARIES = {'pandas', 'polars', 'pyarrow'}

def inspect_namespace(namespace: dict) -> list:
    res = dict()

    for name, value in namespace.items():
        wrapper = nw.from_native(value, eager_only=True, pass_through=True)

        if isinstance(wrapper, nw.DataFrame):
            key = id(value)
            lib = wrapper.implementation.value

            if lib in SUPPORTED_LIBRARIES:
                if key not in res:
                    res[key] = {'names': [], 'shape' : wrapper.shape, 'columns' : [], 'preview' : [], 'index' : None, 'library' : lib}

                    for column, dtype in wrapper.schema.items():
                        res[key]['columns'].append((column, str(dtype)))

                    for row in wrapper.head(10).rows():
                        res[key]['preview'].append(list(row))

                    index = nw.maybe_get_index(wrapper.head(10))
                    if index is not None:
                        res[key]['index'] = list(index)

                res[key]['names'].append(name)

    return list(res.values())
