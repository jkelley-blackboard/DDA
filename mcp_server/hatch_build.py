"""Bundle the repo's schema.json and sql_library/ into the built package.

The server reads its data from the repo it sits in (docs/schema-<version>/ and
sql_library/). Installed somewhere else, for example with
    uvx --from "git+https://github.com/jkelley-blackboard/DDA#subdirectory=mcp_server" dda-schema-mcp
there is no repo beside it, so this hook copies the data into the package as
dda_schema_mcp/_bundled/ while it is built from a full checkout. See
_data_root() in schema_data.py for the lookup order at run time.

An sdist gets the files under src/dda_schema_mcp/_bundled/, inside the package
folder, so a wheel built from that sdist picks them up as ordinary package files.
Editable installs (pip install -e) skip this and read the repo directly.
"""

from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

PROJECT = Path(__file__).resolve().parent
REPO = PROJECT.parent


def _version_key(path: Path) -> tuple:
    return tuple(int(x) for x in path.parent.parent.name.removeprefix("schema-").split("."))


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version: str, build_data: dict) -> None:
        if version == "editable":
            return
        schemas = sorted((REPO / "docs").glob("schema-*/schema/schema.json"), key=_version_key)
        library = REPO / "sql_library"
        if not schemas or not library.is_dir():
            # Building a wheel from an sdist: the data is already inside the
            # package folder. Anything else is a broken checkout.
            if (PROJECT / "src" / "dda_schema_mcp" / "_bundled" / "schema.json").is_file():
                return
            raise RuntimeError("No docs/schema-*/schema/schema.json or sql_library/ found beside mcp_server/")

        prefix = "src/dda_schema_mcp/_bundled" if self.target_name == "sdist" else "dda_schema_mcp/_bundled"
        build_data["force_include"][str(schemas[-1])] = f"{prefix}/schema.json"
        for sql in library.rglob("*.sql"):
            build_data["force_include"][str(sql)] = f"{prefix}/sql_library/{sql.relative_to(library).as_posix()}"
