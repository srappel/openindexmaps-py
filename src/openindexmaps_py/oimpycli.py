# oimpycli.py

import click
import csv
import json
from openindexmaps_py import mapping, oimpy
from jsonschema import validate, ValidationError


def handle_output(content_JSON, print_to_file, quiet):
    """Handle output to console or file"""
    if print_to_file:
        with open(print_to_file, "w") as output_file:
            output_file.write(content_JSON)
            if not quiet:
                click.echo(content_JSON)
            click.echo(f"Written to {output_file.name}")
    else:
        if not quiet:
            click.echo(content_JSON)


@click.group()
def cli():
    pass


@cli.command()
@click.argument("file", type=click.File("r", encoding="utf-8"))
@click.option("--indent", "-i", type=int, default=2, help="JSON indentation level")
@click.option(
    "--print-to-file", "-f", type=click.Path(), help="Write GeoJSON to a file"
)
@click.option("--quiet", is_flag=True, help="Do not print the GeoJSON to the console")
def csv_to_oim(file, indent, print_to_file, quiet):
    """Create an OpenIndexMap from CSV rows with west, south, east and north bounds."""
    try:
        index = oimpy.OpenIndexMap.from_csv(file)
    except (csv.Error, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc
    handle_output(
        json.dumps(index.__geo_interface__, indent=indent), print_to_file, quiet
    )


@cli.command()
@click.argument("file", type=click.File(mode="r"))
@click.option(
    "--indent", "-i", type=int, default=2, help="Define the JSON indentation level"
)
@click.option(
    "--aquery",
    "-q",
    nargs=2,
    type=(str, str),
    default=("", None),
    help=r"Query the file by key-value pair. e.g. `-q label 46-2` to find sheets with the label name 46-2",
)
@click.option(
    "--schema",
    "-s",
    type=click.Path(exists=True),
    help="Provide a file path to a JSON Schema file and validate against it",
)
@click.option(
    "--print-to-file",
    "-f",
    type=click.Path(),
    help="Write output to (geo)json file. e.g. `-f f0303_queryResult.geojson`",
)
@click.option(
    "--quiet",
    is_flag=True,
    type=bool,
    default=False,
    help="Flag. Do not write results to console.",
)
def query(file, indent, aquery, schema, print_to_file, quiet):
    """Query and print OpenIndexMap files to console or to an output file"""
    content = json.load(file)
    assert isinstance(content, dict)

    if aquery[0]:
        k, v = aquery
        click.echo(f"Query: {k}=={v}...\n")

        output_features = [
            oimpy.Sheet.from_feature(feature, collection_crs=content.get("crs"))
            for feature in content.get("features", [])
            if str(feature.get("properties", {}).get(k, "")) == v
        ]
        if not output_features:
            click.echo("No features returned in query. Aborting.")
            return

        output_OIM = oimpy.OpenIndexMap(output_features)
        content_JSON = json.dumps(output_OIM.__geo_interface__, indent=indent)
    else:
        content_JSON = json.dumps(content, indent=indent)

    if schema:
        with open(schema, "r") as schema_file:
            schema_data = json.load(schema_file)
            try:
                validate(instance=content, schema=schema_data)
            except ValidationError as e:
                click.echo(f"Validation error: {e.message}\n")
                return

    handle_output(content_JSON, print_to_file, quiet)


@cli.command()
@click.argument("file", type=click.File(mode="r"))
@click.option(
    "--schema",
    "-s",
    type=click.Path(exists=True),
    help="Path to JSON schema for validation",
)
def map(file, schema):
    """Create a quick Folium map and open it in the browser"""
    json_data = json.load(file)

    if schema:
        with open(schema, "r") as schema_file:
            schema_data = json.load(schema_file)
            try:
                validate(instance=json_data, schema=schema_data)
            except ValidationError as e:
                click.echo(f"Validation error: {e.message}\n")
                return

    try:
        mapping.create_map(json.dumps(json_data))
        click.echo("Map created at html/index.html")
    except Exception as e:
        click.echo(f"Error creating the map: {e}\n")


@cli.command()
@click.argument("files", nargs=-1, type=click.File(mode="r"))
@click.option(
    "--print-to-file",
    "-f",
    type=click.Path(),
    help="Write output to (geo)json file. e.g. `-f f0303_queryResult.geojson`",
)
@click.option(
    "--quiet",
    is_flag=True,
    type=bool,
    default=False,
    help="Flag. Do not write results to console.",
)
def merge(files, print_to_file, quiet):
    """Merge multiple OpenIndexMaps into a single OpenIndexMap."""
    output_feature_sheets = []

    for file in files:
        json_data = json.load(file)
        for feature in json_data.get("features", []):
            feature_properties = dict(feature.get("properties", {}))
            feature_properties["note"] = f"From source file {file.name}"
            feature_sheet = oimpy.Sheet.from_feature(
                {
                    **feature,
                    "properties": feature_properties,
                },
                collection_crs=json_data.get("crs"),
            )
            output_feature_sheets.append(feature_sheet)

    output_oim = oimpy.OpenIndexMap(output_feature_sheets)
    content_JSON = json.dumps(output_oim.__geo_interface__, indent=4)

    handle_output(content_JSON, print_to_file, quiet)


if __name__ == "__main__":
    cli()
