{# Two neighbouring periods that end on the day of the newest posting. #}
{% macro period_counts() -%}
    (select max(published_on) as today, min(published_on) as first_day from {{ ref('jobs') }})
{%- endmacro %}
{% macro in_last_period(day) -%}
    {{ day }} > d.today - {{ var('comparison_days') }}
{%- endmacro %}
{% macro in_previous_period(day) -%}
    {{ day }} <= d.today - {{ var('comparison_days') }} and {{ day }} > d.today - {{ 2 * var('comparison_days') }}
{%- endmacro %}
