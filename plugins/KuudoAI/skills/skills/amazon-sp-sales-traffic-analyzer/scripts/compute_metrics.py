#!/usr/bin/env python3
"""Optional in-memory example for validated Sales and Traffic report rows."""

from __future__ import annotations

import argparse
import gzip
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

MetricRow = dict[str, Any]


def _amount(container: dict[str, Any], key: str) -> float | None:
    value = container.get(key)
    if isinstance(value, dict):
        value = value.get("amount")
    return float(value) if value is not None else None


def _sum(rows: list[MetricRow], key: str) -> float | None:
    if not rows or any(row[key] is None for row in rows):
        return None
    return sum(row[key] for row in rows)


def _valid_subset(rows: list[MetricRow], key: str) -> bool:
    return bool(rows) and all(
        row[key] is not None
        and row[key + "_b2b"] is not None
        and 0 <= row[key + "_b2b"] <= row[key]
        for row in rows
    )


def _currency_status(report: dict[str, Any]) -> tuple[str | None, list[str], int]:
    currencies: set[str] = set()
    missing = 0
    sources = (
        (report.get("salesAndTrafficByDate"), "salesByDate"),
        (report.get("salesAndTrafficByAsin"), "salesByAsin"),
    )
    for rows, sales_key in sources:
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            sales = row.get(sales_key) or {}
            if not isinstance(sales, dict):
                continue
            for amount_key in ("orderedProductSales", "orderedProductSalesB2B"):
                if sales.get(amount_key) is None:
                    continue
                value = sales.get(amount_key)
                code = value.get("currencyCode") if isinstance(value, dict) else None
                if code:
                    currencies.add(str(code))
                else:
                    missing += 1
    observed = sorted(currencies)
    valid = len(observed) == 1 and missing == 0
    return (observed[0] if valid else None, observed, missing)


def _date(value: str | None) -> date | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        # Preserve the reporting calendar day even when the timestamp has an offset.
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _pct(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or not denominator:
        return None
    return numerator / denominator * 100


def _round(value: float | None, places: int = 2) -> float | None:
    if value is None:
        return None
    return round(value, places)


def _flatten(row: MetricRow, grain: str) -> MetricRow:
    sales = row.get("salesBy" + grain) or {}
    traffic = row.get("trafficBy" + grain) or {}
    units = sales.get("unitsOrdered")
    sessions = traffic.get("sessions")
    revenue = _amount(sales, "orderedProductSales")
    b2b = _amount(sales, "orderedProductSalesB2B")
    conversion = traffic.get("unitSessionPercentage")
    if conversion is None:
        conversion = _pct(units, sessions)
    return {
        "date": row.get("date"),
        "parent_asin": row.get("parentAsin"),
        "child_asin": row.get("childAsin"),
        "sku": row.get("sku"),
        "ordered_product_sales": revenue,
        "ordered_product_sales_b2b": b2b,
        "units_ordered": units,
        "units_ordered_b2b": sales.get("unitsOrderedB2B"),
        "total_order_items": sales.get("totalOrderItems"),
        "sessions": sessions,
        "page_views": traffic.get("pageViews"),
        "buy_box_percentage": traffic.get("buyBoxPercentage"),
        "unit_session_percentage": conversion if sessions else None,
        "average_selling_price": revenue / units if units and revenue is not None else None,
        "b2b_revenue_share_pct": _pct(b2b, revenue)
        if revenue is not None and b2b is not None and 0 <= b2b <= revenue
        else None,
    }


def _daily_metrics(
    rows: list[MetricRow], *, anomaly_threshold_pct: float = 20
) -> tuple[list[MetricRow], dict[str, Any]]:
    rows = sorted(rows, key=lambda row: row.get("date") or "")
    revenue = [float(row["ordered_product_sales"]) for row in rows]
    dates = [_date(row["date"]) for row in rows]
    daily_table: list[MetricRow] = []
    run_start = 0
    for index, row in enumerate(rows):
        if index and dates[index] - dates[index - 1] != timedelta(days=1):
            run_start = index
        change = None
        if index > run_start:
            change = _pct(revenue[index] - revenue[index - 1], revenue[index - 1])
        window = revenue[max(run_start, index - 6) : index + 1]
        ma_value = sum(window) / len(window) if len(window) >= 3 else None
        deviation = _pct(row["ordered_product_sales"] - ma_value, ma_value) if ma_value else None
        daily_table.append(
            {
                "date": row["date"],
                "revenue": _round(row["ordered_product_sales"]),
                "b2b_revenue": _round(row["ordered_product_sales_b2b"]),
                "sessions": row["sessions"],
                "page_views": row["page_views"],
                "units": row["units_ordered"],
                "unit_session_pct": _round(row["unit_session_percentage"]),
                "dod_revenue_pct": _round(change),
                "ma7_revenue": _round(ma_value),
                "ma7_days": len(window) if ma_value is not None else None,
                "ma7_deviation_pct": _round(deviation),
                "anomaly": "spike"
                if deviation is not None and deviation >= anomaly_threshold_pct
                else "drop"
                if deviation is not None and deviation <= -anomaly_threshold_pct
                else "",
            }
        )

    dow: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        parsed = _date(row.get("date"))
        if parsed:
            dow[parsed.strftime("%A")].append(float(row["ordered_product_sales"]))
    calendar_order = (
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    )
    dow_averages = {
        day: _round(sum(dow[day]) / len(dow[day])) for day in calendar_order if day in dow
    }
    weekday_values = [value for day in calendar_order[:5] for value in dow.get(day, [])]
    weekend_values = [value for day in calendar_order[5:] for value in dow.get(day, [])]
    weekday_average = sum(weekday_values) / len(weekday_values) if weekday_values else None
    weekend_average = sum(weekend_values) / len(weekend_values) if weekend_values else None
    summary = {
        "period_revenue": _round(sum(revenue)),
        "daily_average_revenue": _round(sum(revenue) / len(revenue)) if revenue else 0,
        "best_day": max(daily_table, key=lambda row: row["revenue"]) if daily_table else None,
        "worst_day": min(daily_table, key=lambda row: row["revenue"]) if daily_table else None,
        "anomaly_threshold_pct": anomaly_threshold_pct,
        "anomaly_count": sum(1 for row in daily_table if row["anomaly"]),
        "weekday_average_revenue": _round(weekday_average),
        "weekend_average_revenue": _round(weekend_average),
        "weekend_vs_weekday_gap_pct": _round(
            _pct((weekend_average or 0) - weekday_average, weekday_average)
            if weekday_average is not None and weekend_average is not None
            else None
        ),
        "day_of_week_average_revenue": dow_averages,
    }
    if len(revenue) - run_start >= 14:
        previous = sum(revenue[-14:-7])
        recent = sum(revenue[-7:])
        summary["wow_revenue_pct"] = _round(_pct(recent - previous, previous))
    else:
        summary["wow_revenue_pct"] = None
    return daily_table, summary


def _compact_asin(row: MetricRow, *, include_money: bool = True) -> MetricRow:
    share = row["buy_box_percentage"]
    return {
        "sku": row["sku"],
        "buy_box_pct": share,
        "buy_box_exposure": "unknown" if share is None else "zero" if share == 0 else "positive",
        "parent_asin": row.get("parent_asin"),
        "child_asin": row.get("child_asin"),
        "revenue": _round(row["ordered_product_sales"]) if include_money else None,
        "sessions": row["sessions"],
        "page_views": row["page_views"],
        "units": row["units_ordered"],
        "unit_session_pct": _round(row.get("unit_session_percentage")),
        "average_selling_price": _round(row.get("average_selling_price"))
        if include_money
        else None,
        "b2b_revenue": _round(row["ordered_product_sales_b2b"]) if include_money else None,
        "b2b_revenue_share_pct": _round(row.get("b2b_revenue_share_pct"))
        if include_money
        else None,
    }


def _top(
    rows: list[MetricRow], key: str, limit: int, *, include_money: bool = True
) -> list[MetricRow]:
    return [
        _compact_asin(row, include_money=include_money)
        for row in sorted(
            (r for r in rows if r[key] is not None), key=lambda r: r[key], reverse=True
        )[:limit]
    ]


def compute_metrics(
    report: dict[str, Any],
    *,
    top_n: int = 10,
    anomaly_threshold_pct: float = 20,
    low_conversion_min_sessions: int = 100,
    low_conversion_max_pct: float = 10,
    b2b_heavy_min_share_pct: float = 50,
) -> dict[str, Any]:
    spec_value = report.get("reportSpecification")
    spec = spec_value if isinstance(spec_value, dict) else {}
    daily_source = report.get("salesAndTrafficByDate")
    asin_source = report.get("salesAndTrafficByAsin")
    daily_source_valid = isinstance(daily_source, list) and all(
        isinstance(row, dict) for row in daily_source
    )
    asin_source_valid = isinstance(asin_source, list) and all(
        isinstance(row, dict) for row in asin_source
    )
    daily = [_flatten(row, "Date") for row in daily_source] if daily_source_valid else []
    asins = [_flatten(row, "Asin") for row in asin_source] if asin_source_valid else []
    top_n = max(1, min(top_n, 50))

    report_options = spec.get("reportOptions")
    report_options = report_options if isinstance(report_options, dict) else {}
    date_granularity = str(report_options.get("dateGranularity") or "DAY").upper()
    marketplace_ids = spec.get("marketplaceIds")
    marketplace_valid = (
        isinstance(marketplace_ids, list)
        and len(marketplace_ids) == 1
        and isinstance(marketplace_ids[0], str)
        and bool(marketplace_ids[0])
    )
    shape_valid = bool(spec) and daily_source_valid and asin_source_valid
    report_type_valid = spec.get("reportType") == "GET_SALES_AND_TRAFFIC_REPORT"
    currency, observed_currencies, missing_currency_values = _currency_status(report)

    dates = [_date(row["date"]) for row in daily]
    unique_dates = None not in dates and len(set(dates)) == len(dates)
    missing_days = None
    # Product-only inputs and coarser periods have no daily series to check.
    window_complete = date_granularity != "DAY" or not dates
    if not window_complete and unique_dates:
        start = _date(spec.get("dataStartTime"))
        end = _date(spec.get("dataEndTime"))
        if start is not None and end is not None and start <= end:
            in_window = sum(start <= day <= end for day in dates)
            missing_days = (end - start).days + 1 - in_window
            window_complete = missing_days == 0 and in_window == len(dates)
    valid_scope = shape_valid and marketplace_valid and report_type_valid and unique_dates
    totals_source = (daily or asins) if valid_scope else []
    total_revenue = _sum(totals_source, "ordered_product_sales")
    total_units = _sum(totals_source, "units_ordered")
    total_sessions = _sum(totals_source, "sessions")
    total_page_views = _sum(totals_source, "page_views")
    total_order_items = _sum(totals_source, "total_order_items")
    buy_box_rows = [
        row
        for row in totals_source
        if row["buy_box_percentage"] is not None and (row["page_views"] or 0) > 0
    ]
    currency_valid = currency is not None
    b2b_revenue = _sum(totals_source, "ordered_product_sales_b2b")
    b2b_units = _sum(totals_source, "units_ordered_b2b")
    b2b_fields_present = b2b_revenue is not None and b2b_units is not None
    sales_subset = currency_valid and _valid_subset(totals_source, "ordered_product_sales")
    units_subset = _valid_subset(totals_source, "units_ordered")

    daily_available = (
        date_granularity == "DAY"
        and bool(daily)
        and valid_scope
        and currency_valid
        and total_revenue is not None
    )
    delta = None
    if daily and asins and valid_scope and window_complete:
        product_sales = _sum(asins, "ordered_product_sales")
        product_units = _sum(asins, "units_ordered")
        delta = {
            "ordered_product_sales": _round(product_sales - total_revenue)
            if currency_valid and product_sales is not None and total_revenue is not None
            else None,
            "units_ordered": product_units - total_units
            if product_units is not None and total_units is not None
            else None,
        }
    daily_table, trend_summary = (
        _daily_metrics(daily, anomaly_threshold_pct=anomaly_threshold_pct)
        if daily_available
        else ([], {})
    )
    products = asins if valid_scope else []
    low_conversion = [
        row
        for row in products
        if row["sessions"] is not None
        and row["sessions"] >= low_conversion_min_sessions
        and row.get("unit_session_percentage") is not None
        and row["unit_session_percentage"] < low_conversion_max_pct
    ]
    b2b_rows = [row for row in products if (row["ordered_product_sales_b2b"] or 0) > 0]
    b2b_heavy = [
        row
        for row in b2b_rows
        if row["b2b_revenue_share_pct"] is not None
        and row["b2b_revenue_share_pct"] >= b2b_heavy_min_share_pct
    ]

    return {
        "layout_version": 1,
        "source": {
            "report_type": spec.get("reportType"),
            "data_start_time": spec.get("dataStartTime"),
            "data_end_time": spec.get("dataEndTime"),
            "marketplace_ids": marketplace_ids if isinstance(marketplace_ids, list) else [],
            "report_options": report_options,
            "currency": currency,
            "analysis_parameters": {
                "top_n": top_n,
                "anomaly_threshold_pct": anomaly_threshold_pct,
                "low_conversion_min_sessions": low_conversion_min_sessions,
                "low_conversion_max_pct": low_conversion_max_pct,
                "b2b_heavy_min_share_pct": b2b_heavy_min_share_pct,
            },
            "observed_start_date": daily_table[0]["date"] if daily_table else None,
            "observed_end_date": daily_table[-1]["date"] if daily_table else None,
            "field_sources": {
                "daily_revenue": "salesAndTrafficByDate[].salesByDate.orderedProductSales.amount",
                "daily_b2b_revenue": "salesAndTrafficByDate[].salesByDate.orderedProductSalesB2B.amount",
                "daily_units": "salesAndTrafficByDate[].salesByDate.unitsOrdered",
                "daily_sessions": "salesAndTrafficByDate[].trafficByDate.sessions",
                "daily_page_views": "salesAndTrafficByDate[].trafficByDate.pageViews",
                "daily_conversion": "salesAndTrafficByDate[].trafficByDate.unitSessionPercentage",
                "asin_revenue": "salesAndTrafficByAsin[].salesByAsin.orderedProductSales.amount",
                "asin_units": "salesAndTrafficByAsin[].salesByAsin.unitsOrdered",
                "asin_sessions": "salesAndTrafficByAsin[].trafficByAsin.sessions",
                "asin_page_views": "salesAndTrafficByAsin[].trafficByAsin.pageViews",
                "asin_conversion": "salesAndTrafficByAsin[].trafficByAsin.unitSessionPercentage",
            },
        },
        "row_counts": {
            "daily_rows": len(daily),
            "asin_rows": len(asins),
            "active_asin_rows": sum(
                1 for row in asins if row["sessions"] or row["ordered_product_sales"]
            ),
            "asins_with_sales": sum(1 for row in asins if row["ordered_product_sales"]),
            "asins_with_traffic": sum(1 for row in asins if row["sessions"]),
        },
        "portfolio": {
            "ordered_product_sales": _round(total_revenue) if currency_valid else None,
            "ordered_product_sales_b2b": _round(b2b_revenue) if currency_valid else None,
            "non_b2b_revenue": _round(total_revenue - b2b_revenue) if sales_subset else None,
            "units_ordered": total_units,
            "units_ordered_b2b": b2b_units,
            "non_b2b_units": total_units - b2b_units if units_subset else None,
            "total_order_items": total_order_items,
            "sessions": total_sessions,
            "page_views": total_page_views,
            "unit_session_pct": _round(_pct(total_units, total_sessions)),
            "b2b_revenue_share_pct": _round(_pct(b2b_revenue, total_revenue))
            if sales_subset
            else None,
            "b2b_units_share_pct": _round(_pct(b2b_units, total_units)) if units_subset else None,
            "average_selling_price": _round(total_revenue / total_units)
            if currency_valid and total_revenue is not None and total_units
            else None,
            "buy_box_pct": _round(
                sum(row["buy_box_percentage"] * row["page_views"] for row in buy_box_rows)
                / sum(row["page_views"] for row in buy_box_rows)
            )
            if buy_box_rows
            else None,
            "buy_box_weight": "page_views" if buy_box_rows else None,
        },
        "daily_trends": {
            "available": daily_available,
            "granularity": date_granularity,
            "reason": None
            if daily_available
            else "Daily trend metrics require a valid single-market report, DAY dateGranularity, unique valid dates, complete sales and one validated currency.",
            "summary": trend_summary,
            "rows": daily_table,
        },
        "asin_rankings": {
            "top_by_revenue": _top(products, "ordered_product_sales", top_n)
            if currency_valid
            else [],
            "top_by_sessions": _top(products, "sessions", top_n, include_money=currency_valid),
            "top_by_units": _top(products, "units_ordered", top_n, include_money=currency_valid),
            "high_traffic_low_conversion": [
                _compact_asin(row, include_money=currency_valid)
                for row in sorted(low_conversion, key=lambda row: row["sessions"], reverse=True)[
                    :top_n
                ]
            ],
        },
        "b2b": {
            "top_by_revenue": _top(b2b_rows, "ordered_product_sales_b2b", top_n)
            if currency_valid
            else [],
            "b2b_heavy_asins": [
                _compact_asin(row)
                for row in sorted(
                    b2b_heavy,
                    key=lambda row: row["ordered_product_sales_b2b"],
                    reverse=True,
                )[:top_n]
            ]
            if currency_valid
            else [],
        },
        "validation": {
            "data_complete": valid_scope and bool(daily or asins) and window_complete,
            "missing_calendar_days": missing_days,
            "unique_valid_dates": unique_dates,
            "data_available": bool(daily or asins),
            "daily_totals_source": ("salesAndTrafficByDate" if daily else "salesAndTrafficByAsin")
            if totals_source
            else None,
            "b2b_fields_present": b2b_fields_present,
            "b2b_available": b2b_revenue is not None or b2b_units is not None,
            "b2b_subset_valid": sales_subset and units_subset,
            "b2b_sales_subset_valid": sales_subset,
            "b2b_units_subset_valid": units_subset,
            "asin_minus_date": delta,
            "buy_box_rows_excluded": len(totals_source) - len(buy_box_rows),
            "currency_valid": currency_valid,
            "observed_currencies": observed_currencies,
            "missing_currency_values": missing_currency_values,
            "report_type_valid": report_type_valid,
            "marketplace_valid": marketplace_valid,
            "has_expected_sp_api_shape": shape_valid,
        },
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compute compact Sales & Traffic metrics JSON.")
    parser.add_argument(
        "--input", required=True, help="Plain or gzip Reports JSON path, or - for stdin"
    )
    parser.add_argument("--metrics-out", help="Optional path for metrics JSON")
    parser.add_argument("--top-n", type=int, default=10, help="Maximum rows in top-N tables")
    parser.add_argument(
        "--anomaly-threshold-pct",
        type=float,
        default=20,
        help="Absolute MA7 deviation percentage used for spike/drop flags",
    )
    parser.add_argument(
        "--low-conversion-min-sessions",
        type=int,
        default=100,
        help="Minimum sessions for the low-conversion ASIN list",
    )
    parser.add_argument(
        "--low-conversion-max-pct",
        type=float,
        default=10,
        help="Exclusive unit-session percentage ceiling for low conversion",
    )
    parser.add_argument(
        "--b2b-heavy-min-share-pct",
        type=float,
        default=50,
        help="Inclusive B2B revenue-share percentage for B2B-heavy ASINs",
    )
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    data = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
    if data.startswith(b"\x1f\x8b"):
        data = gzip.decompress(data)
    report = json.loads(data)
    metrics = compute_metrics(
        report,
        top_n=args.top_n,
        anomaly_threshold_pct=args.anomaly_threshold_pct,
        low_conversion_min_sessions=args.low_conversion_min_sessions,
        low_conversion_max_pct=args.low_conversion_max_pct,
        b2b_heavy_min_share_pct=args.b2b_heavy_min_share_pct,
    )
    payload = json.dumps(metrics, indent=2 if args.pretty else None, sort_keys=False)
    if args.metrics_out:
        Path(args.metrics_out).write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
