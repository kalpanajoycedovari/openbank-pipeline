{# Normalise raw merchant descriptions into clean display names.
   Strips card numbers, location codes, and common prefixes/suffixes. #}
{% macro clean_merchant_name(raw_col) %}
    initcap(
        trim(
            regexp_replace(
                regexp_replace(
                    regexp_replace(lower({{ raw_col }}), '[0-9]{2,}', '', 'g'),
                    '\s+(dd|s/mkts|stores|ltd|plc|gb|uk|co\.uk|com|london|regent st)\s*', ' ', 'g'
                ),
                '\s{2,}', ' ', 'g'
            )
        )
    )
{% endmacro %}