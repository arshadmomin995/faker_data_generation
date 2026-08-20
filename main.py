import os
import sys
import argparse
from pathlib import Path
from DataGenerator import DataGenerator
from utility import logger, current_time


def parse_inputs(argv):
    """Parse CLI args.

    Supports `--count`, `--path`, and repeatable `--field name=dataType`.
    Also accepts legacy `name=dataType` and `count=...` style args.
    Returns: (count:int, path:str|None, fields: list[tuple[str,str]])
    """
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--count", "-c", type=int, default=100)
    parser.add_argument("--path", "-p", type=str, default=None)
    parser.add_argument("--field", "-f", action="append", default=[],
                        help="Field in format name=dataType (repeatable)")

    # parse known args and keep unknown for legacy support
    args, unknown = parser.parse_known_args(argv[1:])

    # support legacy key=value tokens in unknown
    for token in unknown:
        if "=" in token:
            key, val = token.split("=", 1)
            if key == "count":
                try:
                    args.count = int(val)
                except Exception:
                    pass
            elif key == "path":
                args.path = val
            else:
                args.field.append(token)

    # normalize fields into list of tuples
    processed_fields = []
    for f in args.field:
        if "=" in f:
            name, dtype = f.split("=", 1)
        elif ":" in f:
            name, dtype = f.split(":", 1)
        else:
            continue
        processed_fields.append((name.strip(), dtype.strip()))

    return args.count, args.path, processed_fields


if __name__ == "__main__":
    try:
        # to compute execution time
        begin_time = current_time()

        # processing command line argument
        count, path, cli_fields = parse_inputs(sys.argv)

        # default input file inside the package input/ directory
        if not path and not cli_fields:
            default_path = Path(__file__).parent / "input" / "data.xlsx"
            path = str(default_path)

        # validate provided path
        if path:
            p = Path(path)
            if not p.exists():
                logger.error("Path is invalid: %s", path)
                sys.exit(1)
            if p.suffix.replace('.', '') not in ["xls", "xlsx", "odt", "ods"]:
                logger.error("Given file format is invalid, please provide an excel-compatible file")

        datagenerator_obj = DataGenerator(count, path)

        # start with file-based definitions (if any)
        processed_data = datagenerator_obj.read_xls_data() or []

        # append CLI-specified fields (tuples)
        if cli_fields:
            processed_data.extend(cli_fields)

        if processed_data:
            datagenerator_obj.create_files(processed_data)

            minute, second = divmod(current_time() - begin_time, 60)

            logger.info(
                "Execution of %s records ended in : %0.0f minute %0.02f second",
                count, minute, second,
            )

        else:
            logger.error("No fields to generate. Provide --field or a valid input file")

        logger.info("End of script....")

    except Exception as e:
        logger.error(e)
