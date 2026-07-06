select
    {{
        dbt_utils.generate_surrogate_key(['L_orderkey',  'L_linenumber'])
    }} as order_item_key,
    L_orderkey as order_key,
    L_partkey as part_key,
    L_linenumber as line_number,
    L_quantity as quantity,
    L_extendedprice as extended_price,
    L_discount as discount_percentage,
    L_tax as tax_rate
    

from {{ source('tpch', 'lineitem')}}