"""Build and execute DuckDB SQL queries for WEPPcloud datasets."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

from wepppy.query_engine.catalog import DatasetCatalog
from wepppy.query_engine.context import RunContext
from wepppy.query_engine.formatter import QueryResult, format_table
from wepppy.query_engine.payload import DatasetSpec, JoinSpec, QueryPlan, QueryRequest, QuerySource


_GEO_READ_EXTENSIONS = {".geojson", ".fgb", ".gpkg", ".shp"}


def _find_parent_run_root(base: Path) -> Path | None:
    """Best-effort inference of the run root for `_pups` child directories."""
    from .access_scope import current_scope
    scope = current_scope()
    if scope is not None:
        return scope.parent if base == scope.root and scope.parent != base else None
    parts = base.parts
    try:
        idx = parts.index("_pups")
    except ValueError:
        return None
    if idx == 0:
        return None
    return Path(*parts[:idx])


def _resolve_dataset_path(root: Path, fs_path: str, logical_path: str) -> Path:
    """Resolve and validate a catalog dataset filesystem path.

    Catalog logical ids remain stable, but `CatalogEntry.fs_path` may point at a
    physical sidecar or parent-run asset. We must ensure the effective path stays
    within the run boundary (base run root + optional parent for `_pups`).
    """
    dataset_path = Path(fs_path)

    if not dataset_path.is_absolute():
        # Reject traversal in relative fs_path values so joins cannot escape the run root.
        if any(part == ".." for part in dataset_path.parts):
            raise ValueError(f"Invalid fs_path for '{logical_path}': relative paths cannot contain '..'")
        dataset_path = root / dataset_path

    resolved_root = root.resolve(strict=False)
    allowed_roots = [resolved_root]
    parent_root = _find_parent_run_root(resolved_root)
    if parent_root is not None:
        allowed_roots.append(parent_root.resolve(strict=False))

    from .access_scope import check_source
    check_source(dataset_path)
    resolved_dataset = dataset_path.resolve(strict=False)
    for allowed_root in allowed_roots:
        try:
            resolved_dataset.relative_to(allowed_root)
        except ValueError:
            continue
        return resolved_dataset

    allowed = ", ".join(str(path) for path in allowed_roots)
    raise ValueError(
        f"Dataset path for '{logical_path}' escapes allowed roots ({allowed}): '{resolved_dataset}'"
    )


def _escape_sql_literal(value: str) -> str:
    """Escape single quotes within `value` for use inside SQL string literals.

    Args:
        value: String possibly containing single quotes.

    Returns:
        Escaped string safe for SQL literal contexts.
    """
    return value.replace("'", "''")


def _format_value(value: object) -> str:
    """Format a Python value as a SQL literal.

    Args:
        value: Arbitrary Python value destined for SQL.

    Returns:
        SQL literal representation of `value`.
    """
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    return f"'{_escape_sql_literal(str(value))}'"


def _coerce_filter_value(value: object, column_type: str | None, *, operator: str) -> object:
    """Coerce an arbitrary filter value to match the declared Arrow/DuckDB type.

    Args:
        value: Filter value supplied by the request.
        column_type: Arrow type string from the catalog schema.
        operator: SQL operator string (e.g., '=', 'IN').

    Returns:
        Value converted into the appropriate Python type for DuckDB binding.

    Raises:
        ValueError: If the value cannot be coerced into the requested type.
    """
    if column_type is None:
        return value

    normalized = column_type.lower()

    if operator in {"LIKE", "ILIKE"}:
        return str(value)

    try:
        if any(name in normalized for name in ("int", "long")):
            return int(value)
        if any(name in normalized for name in ("float", "double", "real", "decimal")):
            return float(value)
        if "bool" in normalized:
            if isinstance(value, bool):
                return value
            text = str(value).strip().lower()
            if text in {"true", "t", "1", "yes"}:
                return True
            if text in {"false", "f", "0", "no"}:
                return False
            raise ValueError(f"Cannot coerce '{value}' to boolean")
        # default to string for utf8 or unknown types
        return str(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Unable to coerce filter value '{value}' to type '{column_type}'") from exc


def _spatial_geometry_alias(spec: DatasetSpec, catalog: DatasetCatalog) -> str:
    """Return the catalog's geometry column name for a spatial source."""
    entry = catalog.get(spec.path)
    schema = entry.schema if entry else None
    fields = schema.get("fields") if isinstance(schema, dict) else None
    if isinstance(fields, list):
        for field in fields:
            if not isinstance(field, dict):
                continue
            field_type = str(field.get("type", "")).upper()
            name = field.get("name")
            if "GEOMETRY" in field_type and isinstance(name, str) and name:
                return name
    return "geom"


def _dataset_source_sql(
    root: Path,
    spec: DatasetSpec,
    catalog: DatasetCatalog,
    *,
    relation_name: str,
) -> tuple[str, QuerySource]:
    """Return the DuckDB FROM clause component for a dataset and note spatial needs.

    Args:
        root: Root directory for catalog assets.
        spec: Dataset spec referencing the asset.

    Returns:
        Tuple of the SQL fragment and whether spatial extension is required.
    """
    entry = catalog.get(spec.path)
    fs_path = entry.fs_path if entry and entry.fs_path else spec.path
    dataset_path = _resolve_dataset_path(root, fs_path, spec.path)
    from wepppy.wepp.interchange import _roads_lifecycle as roads_lifecycle

    if spec.path == "wepp/output/interchange/H.wq.daily.parquet" and dataset_path != root.resolve() / spec.path:
        raise ValueError("Daily chemistry must belong to the selected run")
    if roads_lifecycle.current_path(spec.path):
        expected = root.resolve() / spec.path
        if dataset_path != expected:
            raise roads_lifecycle.RoadsResultsUnavailable('Current Roads dataset cannot alias another source.')
        with roads_lifecycle.current_read(root):
            pass
    suffix = dataset_path.suffix.lower()
    requires_spatial = suffix in _GEO_READ_EXTENSIONS
    geometry_alias = _spatial_geometry_alias(spec, catalog) if requires_spatial else "geom"
    source = QuerySource(
        relation_name=relation_name,
        path=dataset_path.as_posix(),
        spatial=requires_spatial,
        geometry_alias=geometry_alias,
    )
    quoted_relation = _quote_identifier(relation_name)

    if requires_spatial:
        geometry_wkb = _quote_identifier("__wepp_geometry_wkb")
        reader = (
            f"(SELECT * EXCLUDE ({geometry_wkb}), "
            f"ST_GeomFromWKB({geometry_wkb}) AS {_quote_identifier(geometry_alias)} "
            f"FROM {quoted_relation})"
        )
    else:
        reader = quoted_relation

    reader = _apply_identifier_aliases(reader, spec.path, catalog)

    return f"{reader} AS {spec.alias}", source


_SIMPLE_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _quote_identifier(identifier: str) -> str:
    """Quote an identifier when required to preserve case."""
    if _SIMPLE_IDENTIFIER_RE.match(identifier):
        return identifier
    escaped = identifier.replace('"', '""')
    return f'"{escaped}"'


def _apply_identifier_aliases(reader_sql: str, rel_path: str, catalog: DatasetCatalog) -> str:
    """Ensure canonical identifier aliases (topaz/wepp) exist for each dataset."""
    entry = catalog.get(rel_path)
    schema = entry.schema if entry else None
    fields = schema.get("fields") if isinstance(schema, dict) else None
    column_names: set[str] = set()
    if isinstance(fields, list):
        for field in fields:
            if isinstance(field, dict):
                name = field.get("name")
                if isinstance(name, str):
                    column_names.add(name)

    alias_exprs: list[str] = []
    alias_exprs.extend(_build_alias_expressions(column_names, ("topaz_id", "TopazID"), "BIGINT"))
    alias_exprs.extend(_build_alias_expressions(column_names, ("wepp_id", "WeppID"), "BIGINT"))

    if not alias_exprs:
        return reader_sql
    computed = ", ".join(alias_exprs)
    return f"(SELECT *, {computed} FROM {reader_sql})"


def _build_alias_expressions(
    column_names: set[str],
    names: tuple[str, str],
    cast_type: str,
) -> list[str]:
    """Create SELECT expressions that add/cast alias columns when necessary."""
    alias_exprs: list[str] = []
    available = [name for name in names if name in column_names]
    if not available:
        return alias_exprs

    def _coalesce_expression(choices: list[str]) -> str:
        quoted = [_quote_identifier(choice) for choice in choices]
        if len(quoted) == 1:
            return quoted[0]
        return f"COALESCE({', '.join(quoted)})"

    for alias_name in names:
        if alias_name in column_names:
            continue
        sources = [name for name in available if name != alias_name]
        if not sources:
            continue
        source_expr = _coalesce_expression(sources)
        alias_exprs.append(f"CAST({source_expr} AS {cast_type}) AS {_quote_identifier(alias_name)}")

    return alias_exprs


def _qualify_join_column(alias: str, column: str) -> str:
    """Return an alias-qualified column reference suitable for join conditions.

    Args:
        alias: Dataset alias in scope.
        column: Column name or expression.

    Returns:
        Column reference that is safe to embed within a JOIN condition.

    Raises:
        ValueError: If the column name is empty.
    """
    column = column.strip()
    if not column:
        raise ValueError("Join column name cannot be empty")

    if "." in column:
        # Assume already qualified or expression-based; leave unchanged.
        return column

    if column.startswith('"') and column.endswith('"'):
        return f"{alias}.{column}"

    if _SIMPLE_IDENTIFIER_RE.match(column):
        return f"{alias}.{column}"

    escaped = column.replace('"', '""')
    return f'{alias}."{escaped}"'


def _build_join_clause(
    join_spec: JoinSpec,
    alias_to_spec: dict[str, DatasetSpec],
    used_aliases: set[str],
    root: Path,
    catalog: DatasetCatalog,
    relation_name: str,
) -> tuple[str, str, QuerySource]:
    """Build the SQL fragment for a JOIN clause and record spatial requirements.

    Args:
        join_spec: Normalised join definition.
        alias_to_spec: Mapping of alias to dataset spec.
        used_aliases: Aliases already consumed in the FROM/JOIN clauses.
        root: Catalog root directory.

    Returns:
        Tuple of SQL fragment, right-side alias, and spatial requirement flag.

    Raises:
        ValueError: If aliases are referenced before they exist or repeated.
    """
    if join_spec.left not in used_aliases:
        raise ValueError(f"Join references alias '{join_spec.left}' before it appears in the FROM clause")
    if join_spec.right not in alias_to_spec:
        raise ValueError(f"Join references unknown alias '{join_spec.right}'")
    if join_spec.right in used_aliases:
        raise ValueError(f"Join alias '{join_spec.right}' referenced multiple times in join list")

    right_spec = alias_to_spec[join_spec.right]
    join_source, source = _dataset_source_sql(
        root,
        right_spec,
        catalog,
        relation_name=relation_name,
    )
    used_aliases.add(join_spec.right)

    conditions = [
        f"{_qualify_join_column(join_spec.left, left_col)} = {_qualify_join_column(join_spec.right, right_col)}"
        for left_col, right_col in zip(join_spec.left_on, join_spec.right_on)
    ]
    condition_sql = " AND ".join(conditions)
    join_clause = f"{join_spec.join_type} JOIN {join_source} ON {condition_sql}"
    return join_clause, join_spec.right, source


def build_query_plan(payload: QueryRequest, catalog: DatasetCatalog) -> QueryPlan:
    """Translate a query payload into an executable DuckDB plan.

    Args:
        payload: Normalised request containing dataset, join, and filter specs.
        catalog: Activated catalog describing available datasets and schemas.

    Returns:
        A QueryPlan containing SQL text, bound parameters, and spatial flag.

    Raises:
        FileNotFoundError: If any referenced dataset path is missing.
        ValueError: If joins, filters, or dataset definitions are invalid.
    """
    dataset_specs = payload.dataset_specs
    if not dataset_specs:
        raise ValueError("At least one dataset must be specified")

    catalog_root = catalog.root if isinstance(catalog.root, Path) else Path(catalog.root)

    alias_to_spec = {spec.alias: spec for spec in dataset_specs}
    missing_paths = [spec.path for spec in dataset_specs if not catalog.has(spec.path)]
    if missing_paths:
        raise FileNotFoundError(missing_paths[0])

    base_spec = dataset_specs[0]
    from_clause, base_source = _dataset_source_sql(
        catalog_root,
        base_spec,
        catalog,
        relation_name="__wepp_source_0",
    )
    sources = [base_source]
    requires_spatial = base_source.spatial
    used_aliases = {base_spec.alias}

    join_clauses: list[str] = []
    for source_index, join_spec in enumerate(payload.join_specs, start=1):
        clause, _, source = _build_join_clause(
            join_spec,
            alias_to_spec,
            used_aliases,
            catalog_root,
            catalog,
            relation_name=f"__wepp_source_{source_index}",
        )
        join_clauses.append(clause)
        sources.append(source)
        requires_spatial = requires_spatial or source.spatial

    if used_aliases != set(alias_to_spec):
        missing_aliases = sorted(set(alias_to_spec) - used_aliases)
        raise ValueError(f"No join specified for dataset alias(es): {', '.join(missing_aliases)}")

    select_parts: list[str] = []
    group_by = payload.group_by or []

    if payload.columns:
        select_parts.extend(payload.columns)
    elif group_by:
        select_parts.extend(group_by)
    else:
        select_parts.extend([])

    for computed in payload.computed_column_specs:
        select_parts.append(f"{computed.sql} AS {computed.alias}")

    for aggregation in payload.aggregation_specs:
        expression = aggregation.sql
        if aggregation.alias:
            select_parts.append(f"{expression} AS {aggregation.alias}")
        else:
            select_parts.append(expression)

    if not select_parts:
        select_parts.append("*")

    select_sql = ", ".join(select_parts)
    sql_parts = [f"SELECT {select_sql}", "FROM", from_clause]
    if join_clauses:
        sql_parts.extend(join_clauses)

    if payload.filters:
        filter_clauses = []
        for filt in payload.filters:
            column = filt["column"]
            operator = filt["operator"]
            value = filt.get("value")

            if "." in column:
                alias_part, column_name = column.split(".", 1)
            else:
                alias_part, column_name = base_spec.alias, column

            if alias_part not in alias_to_spec:
                raise ValueError(f"Filter references unknown dataset alias '{alias_part}'")
            dataset_spec = alias_to_spec[alias_part]
            column_type = catalog.get_column_type(dataset_spec.path, column_name)

            if operator in {"IS NULL", "IS NOT NULL"}:
                filter_clauses.append(f"{column} {operator}")
                continue

            if operator == "BETWEEN":
                low, high = value  # type: ignore
                low_cast = _coerce_filter_value(low, column_type, operator=operator)
                high_cast = _coerce_filter_value(high, column_type, operator=operator)
                filter_clauses.append(
                    f"{column} BETWEEN {_format_value(low_cast)} AND {_format_value(high_cast)}"
                )
                continue

            if operator in {"IN", "NOT IN"}:
                values = value  # type: ignore
                cast_values = [
                    _format_value(_coerce_filter_value(item, column_type, operator=operator))
                    for item in values
                ]
                filter_clauses.append(f"{column} {operator} ({', '.join(cast_values)})")
                continue

            typed_value = _coerce_filter_value(value, column_type, operator=operator)
            formatted_value = _format_value(typed_value)
            filter_clauses.append(f"{column} {operator} {formatted_value}")

        sql_parts.append("WHERE " + " AND ".join(filter_clauses))

    if group_by and payload.aggregation_specs:
        group_by_sql = ", ".join(group_by)
        sql_parts.append(f"GROUP BY {group_by_sql}")

    if payload.order_by:
        order_by_sql = ", ".join(payload.order_by)
        sql_parts.append(f"ORDER BY {order_by_sql}")

    sql = " ".join(sql_parts)

    if payload.limit:
        sql += f" LIMIT {payload.limit}"
    return QueryPlan(sql=sql, params=[], requires_spatial=requires_spatial, sources=sources)


def run_query(
    run_context: RunContext, payload: QueryRequest, *,
    authorize: Callable[[RunContext], None] | None = None,
) -> QueryResult:
    """Execute a QueryRequest against DuckDB and format the results.

    Args:
        run_context: Resolved run metadata with catalog and working paths.
        payload: Query request to execute.
        authorize: Optional boundary policy check on the final refreshed context,
            run before query planning or reading dataset rows.

    Returns:
        QueryResult with JSON-safe records, optional schema, and metadata.
    """
    from wepppy.query_engine.context import refresh_run_context

    refresh_run_context(run_context, [spec.path for spec in payload.dataset_specs])
    if authorize is not None:
        authorize(run_context)
    plan = build_query_plan(payload, run_context.catalog)
    from wepppy.query_engine.executor import DuckDBExecutor

    executor = DuckDBExecutor(run_context.base_dir)
    table = executor.execute(
        plan.sql,
        plan.params,
        use_spatial=plan.requires_spatial,
        sources=plan.sources,
    )
    return format_table(
        table,
        include_schema=payload.include_schema,
        sql=plan.sql if payload.include_sql else None,
        reshape=payload.reshape_spec,
    )
