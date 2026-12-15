"""Adapter of native verified/actual feedback metric filter.
Numeric feedback values are a test-only projection to prior_comp, NOT compensation.
"""
from stretch.native_cf.content_api.data_layer.w7_publication import Metric, planning_metrics

def history(memory, customer_id, order_id):
    store = {}
    for row in memory.get(customer_id, []):
        if row.get("order_id") != order_id:
            continue
        metric = Metric(publication_key=(customer_id, order_id), date=row["date"],
                        source=row["source"], version=row["version"], value=row["value"],
                        actual=row["actual"], verified=row["verified"], utm=row.get("utm", ""),
                        name=row.get("name", "views"))
        old = store.get(metric.key)
        if old is None or old.version < metric.version:
            store[metric.key] = metric
    valid = planning_metrics(store)
    events = [{"order_id": order_id, "amount": m.value, "at": m.date, "by": "system"} for m in valid]
    return {"prior_comp": sum(e["amount"] for e in events), "events": events, "notes": []}
