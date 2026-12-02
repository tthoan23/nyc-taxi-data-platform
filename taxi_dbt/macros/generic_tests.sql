{# Test dùng chung (GĐ4). Test trả về các dòng vi phạm; không có dòng nào thì đạt. #}

{# Biểu thức phải đúng ở mọi dòng. Biểu thức cho NULL được tính là vi phạm. #}
{% test expression_is_true(model, expression) %}
select * from {{ model }} where not coalesce({{ expression }}, false)
{% endtest %}

{# Bảng phải có đúng số dòng (seed và dimension, báo cáo mục 5) #}
{% test row_count_equals(model, expected) %}
select count(*) as actual_rows from {{ model }} having count(*) <> {{ expected }}
{% endtest %}
