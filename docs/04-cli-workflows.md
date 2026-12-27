# Chapter 4: CLI Workflows

## Current CLI Surface

The [Click command group](../src/openindexmaps_py/oimpycli.py) provides four commands.

- `query`
- `map`
- `merge`
- `csv-to-oim`

## `csv-to-oim`

Create one sheet per row of a UTF-8 CSV file. For example, save the following as `sheets.csv`.

```csv
label,west,south,east,north,datePub,available,location
007,-93.5,44,-92,45,1912,false,"St Paul, MN"
008,170,-10,-170,10,2008,true,
```

```sh
python -m openindexmaps_py.oimpycli csv-to-oim sheets.csv -f index.geojson --quiet
```

Use `-` for standard input. Omit `-f` and `--quiet` to print the GeoJSON. The `-i` option sets the indentation.

Each row needs `west`, `south`, `east` and `north` in WGS84 decimal degrees. The second row crosses the antimeridian, so its west longitude exceeds its east longitude. The importer uses the same bounding-box geometry as `Sheet`. Use GeoJSON for existing geometries or other coordinate systems. The columns `geometry`, `properties`, `type` and `crs` are reserved for GeoJSON.

Use property names as column headers. The importer keeps text such as `007` intact, reads `available`, `contLines`, `bathLines` and `photomos` as true or false, and stores a `location` cell as a single place name in a list. Empty optional cells become null.

To import an open CSV file in Python, pass the text stream to `OpenIndexMap.from_csv`.

```python
from openindexmaps_py.oimpy import OpenIndexMap

with open("sheets.csv", encoding="utf-8-sig", newline="") as source:
    index = OpenIndexMap.from_csv(source)
```

## `query`

The `query` command reads a JSON file and either:

- prints the file back out as formatted JSON, or
- filters features by one property key and one value

When filtering is requested, it creates new `Sheet` objects from matching feature properties and wraps them in a new `OpenIndexMap`.

It also optionally validates the original loaded content against a supplied schema file.

Supported options in code are:

- `--indent` / `-i`
- `--aquery` / `-q`
- `--schema` / `-s`
- `--print-to-file` / `-f`
- `--quiet`

The CLI tests in [`tests/test_oimpycli.py`](/Users/srappel/Documents/github/openindexmaps-py/tests/test_oimpycli.py) confirm query behavior with and without schemas.

## `map`

The `map` command loads a JSON file, optionally validates it against a schema, and passes it to `mapping.create_map()`. On success it prints:

`Map created at html/index.html`

The implementation does not itself open a browser. It only creates the map output.

## `merge`

The `merge` command accepts multiple input files, reads each file's `features`, adds a `note` property indicating the source filename, reconstructs each feature as a `Sheet`, and returns a merged `OpenIndexMap`.

It supports:

- `--print-to-file` / `-f`
- `--quiet`

The merge behavior is also covered by [`tests/test_oimpycli.py`](/Users/srappel/Documents/github/openindexmaps-py/tests/test_oimpycli.py).

## What needs to be done

- creating new OpenIndexMaps from scratch
- editing existing records
- reconciling or diffing two collections

## Follow-Up Items

- there is no console-script packaging entry point
- `query` validates the original input content, not the filtered output content
- the docstring for `map` says it will open a browser, but the current command only writes output and echoes a path
