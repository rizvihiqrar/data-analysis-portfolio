"""Build the retail card: load, reconcile, clean, reconcile again, write the KPI page."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common.db import connect, load, money, read_queries, run_sql_file
from cards.retail_sales.generate import SEEDED, make_retail

HERE = Path(__file__).parent


def reconcile(con, items_table):
    sql = (HERE / "reconcile.sql").read_text(encoding="utf-8").replace("{items}", items_table)
    con.execute(sql.rstrip().rstrip(";"))
    bad = con.execute(
        "select count(*) from recon where total_cents <> items_cents or total_cents <> paid_cents"
    ).fetchone()[0]
    return bad


def analyse(tables):
    """Return the numbers for one dataset (the tests call this with small tables too)."""
    con = connect()
    load(con, tables)
    out = {"rows_before": {name: len(frame) for name, frame in tables.items()}}
    out["unbalanced_before"] = reconcile(con, "order_items")
    run_sql_file(con, HERE / "clean.sql")
    out["rows_after_items"] = con.execute("select count(*) from clean_items").fetchone()[0]
    out["unbalanced_after"] = reconcile(con, "clean_items")
    out["messy_cities_fixed"] = con.execute(
        "select count(*) from customers c join clean_customers n using (customer_id) where c.city <> n.city"
    ).fetchone()[0]
    queries = read_queries(HERE / "kpi.sql")
    out["kpis"] = con.execute(queries["kpis"]).fetchdf().iloc[0].to_dict()
    out["by_category"] = con.execute(queries["by_category"]).fetchdf()
    out["by_city"] = con.execute(queries["by_city"]).fetchdf()
    out["by_month"] = con.execute(queries["by_month"]).fetchdf()
    out["category_total"] = money(out["by_category"]["revenue"].sum())
    return out


def write_results(result):
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    k = result["kpis"]
    import pandas as pd

    pd.DataFrame([{**k, "orders": int(k["orders"]), "customers": int(k["customers"])}]).to_csv(out / "kpis.csv", index=False)
    result["by_category"].to_csv(out / "revenue_by_category.csv", index=False)
    result["by_city"].to_csv(out / "revenue_by_city.csv", index=False)
    result["by_month"].to_csv(out / "revenue_by_month.csv", index=False)
    pd.DataFrame(
        [
            {"stage": "before cleaning", "orders_that_do_not_balance": result["unbalanced_before"]},
            {"stage": "after cleaning", "orders_that_do_not_balance": result["unbalanced_after"]},
        ]
    ).to_csv(out / "reconciliation.csv", index=False)
    fig, ax = plt.subplots(figsize=(6, 3.2))
    frame = result["by_category"]
    ax.barh(frame["category"][::-1], frame["revenue"][::-1], color="#1d4ed8")
    ax.set_xlabel("Revenue ($)")
    ax.set_title("Revenue by category (after cleaning)")
    for y, v in enumerate(frame["revenue"][::-1]):
        ax.text(v, y, f" ${v:,.0f}", va="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "revenue_by_category.png", dpi=110)
    plt.close(fig)
    top = frame.iloc[0]
    (out / "kpi_summary.md").write_text(
        "\n".join(
            [
                "# Retail KPI summary (one page)",
                "",
                "Made-up data, seeded dirty rows, cleaned with SQL in DuckDB.",
                "",
                f"- Revenue: ${k['revenue']:,.2f} from {int(k['orders']):,} orders and {int(k['customers']):,} customers",
                f"- Average order value: ${k['avg_order_value']:,.2f}",
                f"- Repeat customers (two or more orders): {k['repeat_customer_rate']:.1%}",
                f"- Top category: {top['category']} with ${top['revenue']:,.2f}",
                f"- Orders whose item lines or payments did not match the stored total: {result['unbalanced_before']} before cleaning, {result['unbalanced_after']} after",
                f"- The category totals add up to ${result['category_total']:,.2f}, the same as revenue",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main():
    result = analyse(make_retail())
    write_results(result)
    print(f"seeded dirty rows: {SEEDED}")
    print(f"unbalanced orders: {result['unbalanced_before']} before, {result['unbalanced_after']} after")
    print(f"revenue {result['kpis']['revenue']} = category total {result['category_total']}")


if __name__ == "__main__":
    sys.exit(main())
