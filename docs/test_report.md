# Test report

Run on 2026-12-23, Python 3.13.18. Command: `python -m pytest -v`

```
============================= test session starts ==============================
platform linux -- Python 3.13.18, pytest-9.1.1, pluggy-1.6.0 -- /usr/local/bin/python3
rootdir: .
plugins: platformdirs-4.13.5, anyio-4.15.1
collecting ... collected 38 items

tests/test_billing.py::test_bill_total_discount_and_stock_deduction PASSED [  2%]
tests/test_billing.py::test_cannot_oversell_even_across_two_lines PASSED [  5%]
tests/test_billing.py::test_failed_bill_changes_nothing PASSED           [  7%]
tests/test_billing.py::test_bad_quantity_rejected[-1] PASSED             [ 10%]
tests/test_billing.py::test_bad_quantity_rejected[0] PASSED              [ 13%]
tests/test_billing.py::test_bad_quantity_rejected[1.5] PASSED            [ 15%]
tests/test_billing.py::test_bad_quantity_rejected[abc] PASSED            [ 18%]
tests/test_billing.py::test_bad_quantity_rejected[] PASSED               [ 21%]
tests/test_billing.py::test_bad_discount_rejected[-5] PASSED             [ 23%]
tests/test_billing.py::test_bad_discount_rejected[101] PASSED            [ 26%]
tests/test_billing.py::test_bad_discount_rejected[NaN] PASSED            [ 28%]
tests/test_billing.py::test_bad_discount_rejected[Infinity] PASSED       [ 31%]
tests/test_billing.py::test_bad_discount_rejected[free] PASSED           [ 34%]
tests/test_billing.py::test_empty_bill_rejected PASSED                   [ 36%]
tests/test_billing.py::test_expired_product_cannot_be_sold PASSED        [ 39%]
tests/test_validation_and_reports.py::test_invalid_product_rejected[name- ] PASSED [ 42%]
tests/test_validation_and_reports.py::test_invalid_product_rejected[unit_price--1] PASSED [ 44%]
tests/test_validation_and_reports.py::test_invalid_product_rejected[unit_price-0] PASSED [ 47%]
tests/test_validation_and_reports.py::test_invalid_product_rejected[stock_qty--3] PASSED [ 50%]
tests/test_validation_and_reports.py::test_invalid_product_rejected[reorder_level-x] PASSED [ 52%]
tests/test_validation_and_reports.py::test_invalid_product_rejected[expiry_date-2027-02-30] PASSED [ 55%]
tests/test_validation_and_reports.py::test_invalid_product_rejected[expiry_date-31/01/2027] PASSED [ 57%]
tests/test_validation_and_reports.py::test_duplicate_name_rejected_but_reusable_after_delete PASSED [ 60%]
tests/test_validation_and_reports.py::test_import_is_all_or_nothing PASSED [ 63%]
tests/test_validation_and_reports.py::test_import_adds_then_updates PASSED [ 65%]
tests/test_validation_and_reports.py::test_revenue_kpis_and_discount_share PASSED [ 68%]
tests/test_validation_and_reports.py::test_slow_moving_and_low_stock PASSED [ 71%]
tests/test_validation_and_reports.py::test_csv_formula_is_neutralised PASSED [ 73%]
tests/test_web.py::test_login_success_and_failure PASSED                 [ 76%]
tests/test_web.py::test_password_is_hashed PASSED                        [ 78%]
tests/test_web.py::test_pages_need_login PASSED                          [ 81%]
tests/test_web.py::test_cashier_can_only_bill PASSED                     [ 84%]
tests/test_web.py::test_cashier_cannot_read_another_users_bill PASSED    [ 86%]
tests/test_web.py::test_billing_through_the_web_and_downloads PASSED     [ 89%]
tests/test_web.py::test_bad_input_shows_message_instead_of_crashing PASSED [ 92%]
tests/test_web.py::test_every_admin_page_and_export_loads PASSED         [ 94%]
tests/test_web.py::test_reports_with_no_sales PASSED                     [ 97%]
tests/test_web.py::test_post_without_csrf_token_is_rejected PASSED       [100%]

============================== 38 passed in 8.13s ==============================
```
