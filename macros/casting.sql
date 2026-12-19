{#
  Small helpers so the same staging SQL runs on DuckDB and BigQuery.
  The raw layer is all text; these turn empty strings into NULL and cast safely,
  so one bad value becomes NULL (and is caught by a test) instead of failing the run.
#}

{% macro to_timestamp(column) -%}
    {{ dbt.safe_cast("nullif(trim(" ~ column ~ "), '')", api.Column.translate_type("timestamp")) }}
{%- endmacro %}

{% macro to_numeric(column) -%}
    {{ dbt.safe_cast("nullif(trim(" ~ column ~ "), '')", dbt.type_numeric()) }}
{%- endmacro %}

{% macro to_int(column) -%}
    {{ dbt.safe_cast("nullif(trim(" ~ column ~ "), '')", dbt.type_int()) }}
{%- endmacro %}

{% macro to_text(column) -%}
    nullif(trim({{ column }}), '')
{%- endmacro %}
