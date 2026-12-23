{# Regular expressions here use only what RE2 (DuckDB) and PostgreSQL understand in the same way: no "\b". #}

{% macro plain_text(html) -%}
    trim(
        regexp_replace(
        regexp_replace(
        replace(replace(replace(replace(replace(replace(
        regexp_replace(
        regexp_replace({{ html }}, '<(br|/p|/li|/ul|/div|/h[1-6])[^>]*>', chr(10), 'gi'),
            '<[^>]+>', ' ', 'g'),
            '&nbsp;', ' '), '&#39;', ''''), '&quot;', '"'), '&lt;', '<'), '&gt;', '>'), '&amp;', '&'),
            '[ \t\r]+', ' ', 'g'),
            '\s*\n\s*', chr(10), 'g')
    )
{%- endmacro %}

{# Words without punctuation, case and spaces: "Backend-Entwickler (m/w/d)" becomes "backendentwickler". #}
{% macro match_key(value, noise) -%}
    regexp_replace(
        regexp_replace(lower({{ value }}), '{{ noise }}', ' ', 'g'),
        '[\s.,:;|/()&"''–—_-]+', '', 'g'
    )
{%- endmacro %}
