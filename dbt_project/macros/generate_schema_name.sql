{# Custom schema naming.
   Default dbt-postgres behaviour concatenates {profile_schema}_{model_schema},
   which produces 'staging_staging' or 'openbank_staging'. We want clean
   schema names matching the medallion architecture: staging, marts, ml. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}