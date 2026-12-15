"""Quote boundary v1: consume PR53 results, never calculate prices here.

All readers are trusted server-side dependencies, not request payloads.
The legacy engine has no target-date contract: its bridge is deliberately
disabled until CORE can supply a date-aware, independently verified reader.
"""
from dataclasses import dataclass, asdict
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Callable
from ..inventory_provenance import source_hash

VERSION = "quote.v1"
OPTIONS = {"LOAN": "LOAN", "INSTALMENT": "STANDARD", "EARLY_FULL": "EARLY_FULL"}
BASE_TOKENS = frozenset(("LISTED_PRICE_VND", "DISCOUNT_VND", "GIFT_VND",
    "AFTER_DISCOUNT_VND", "VAT_VND", "CONTRACT_VND", "MAINTENANCE_VND", "TOTAL_VND"))
LOAN_TOKENS = frozenset(("LOAN_VND", "EQUITY_VND", "FIRST_MONTH_VND"))
# A trusted gate resolver supplies evidence; a client boolean never unlocks.
REQUIRED_GATES = frozenset(("G_FIN", "TARGET_DATE", "AUTHORITY", "ROUNDING", "INDEPENDENT_EXPECTED"))

class QuoteBlocked(ValueError):
    pass

def iso_date(value):
    if not isinstance(value, str):
        raise QuoteBlocked("INVALID_DATE")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise QuoteBlocked("INVALID_DATE") from exc
    if parsed.isoformat() != value:
        raise QuoteBlocked("INVALID_DATE")
    return parsed

def money(value):
    if isinstance(value, (float, bool)) or value is None:
        raise QuoteBlocked("INVALID_EXACT_VALUE")
    try:
        d = Decimal(value)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise QuoteBlocked("INVALID_EXACT_VALUE") from exc
    if not d.is_finite() or d != d.to_integral_value():
        raise QuoteBlocked("INVALID_EXACT_VALUE")
    return str(int(d))

@dataclass(frozen=True)
class QuoteRequest:
    project_id: str
    unit_id: str
    policy_id: str
    package_id: str | None
    payment_option: str
    target_date: str
    scope: str
    discount_layer_ids: tuple[str, ...]
    client_versions: tuple[tuple[str, str], ...]
    ltv_pct: str | None = None
    term_months: int | None = None
    repayment_method: str | None = None
    prepay_month: int | None = None

    def validate(self):
        iso_date(self.target_date)
        if (not all((self.project_id, self.unit_id, self.policy_id))
                or self.scope not in ("DEMO", "LIVE")
                or self.payment_option not in OPTIONS
                or not self.discount_layer_ids
                or len(set(self.discount_layer_ids)) != len(self.discount_layer_ids)):
            raise QuoteBlocked("INVALID_REQUEST")
        versions = dict(self.client_versions)
        required = {"unit", "policy", "rule", "rounding", "land"}
        if self.payment_option == "LOAN":
            required.add("package")
            try:
                if not isinstance(self.ltv_pct,str):
                    raise ValueError
                ltv = Decimal(self.ltv_pct)
                if not ltv.is_finite() or not 0 < ltv <= 100:
                    raise ValueError
            except (ValueError, TypeError, InvalidOperation) as exc:
                raise QuoteBlocked("INVALID_LTV") from exc
            if (not self.package_id or type(self.term_months) is not int
                    or self.term_months <= 0 or self.repayment_method not in ("DECLINING", "ANNUITY")
                    or (self.prepay_month is not None and (type(self.prepay_month) is not int
                        or not 1 <= self.prepay_month <= self.term_months))):
                raise QuoteBlocked("INVALID_LOAN")
        elif any(v is not None for v in (self.package_id, self.ltv_pct, self.term_months,
                                        self.repayment_method, self.prepay_month)):
            raise QuoteBlocked("AMBIGUOUS_OPTION")
        if len(versions) != len(self.client_versions) or not required <= versions.keys() or not all(versions.values()):
            raise QuoteBlocked("MISSING_VERSIONS")
        return versions

def locked(reason):
    return {"version": VERSION, "locked": True, "status": "LOCKED",
            "lock_reasons": [str(reason)], "tokens": {}}

def require_window(row, target_date):
    if not row.get("valid_from") or not row.get("valid_to"):
        raise QuoteBlocked("MISSING_VALIDITY")
    if not iso_date(row["valid_from"]) <= iso_date(target_date) <= iso_date(row["valid_to"]):
        raise QuoteBlocked("OUTSIDE_VALIDITY")

def validate_sources(req, sources):
    versions = req.validate()
    if sources.get("versions") != versions:
        raise QuoteBlocked("SOURCE_VERSION_CHANGED")
    if any(sources.get(k) != getattr(req, k) for k in
           ("project_id", "unit_id", "policy_id", "package_id", "scope", "target_date")):
        raise QuoteBlocked("SOURCE_SCOPE_MISMATCH")
    if sources.get("status") != "AVAILABLE" or sources.get("eligible") is not True:
        raise QuoteBlocked("UNIT_NOT_ELIGIBLE")
    if sources.get("discount_layer_ids") != list(req.discount_layer_ids):
        raise QuoteBlocked("LAYER_MISMATCH")
    if sources.get("land_price") is None:
        raise QuoteBlocked("MISSING_LAND_PRICE")
    if Decimal(money(sources["land_price"])) < 0:
        raise QuoteBlocked("INVALID_LAND_PRICE")
    if not sources.get("source_hash"):
        raise QuoteBlocked("MISSING_SOURCE_HASH")
    require_window(sources, req.target_date)
    if req.package_id:
        require_window(sources.get("package_validity", {}), req.target_date)

def request_hash(req):
    return source_hash(asdict(req))

def read_quote(req: QuoteRequest, *, source_reader: Callable, engine_reader: Callable,
               gate_reader: Callable):
    """Return locked (no values) or an immutable-by-digest snapshot DTO.
    engine_reader wraps the single PR53 calculation/run service. It must return
    an independently verified persisted run, never client-supplied totals.
    """
    try:
        req.validate()
        sources = source_reader(req)
        validate_sources(req, sources)
        gates = gate_reader(req)
        if not all(isinstance(gates.get(k), str) and gates[k].strip() for k in REQUIRED_GATES):
            raise QuoteBlocked("FULL_G_FIN_OR_AUTHORITY_BLOCKED")
        run = engine_reader(req)
        if run.get("check_status") != "MATCH" or run.get("locked") is not False:
            raise QuoteBlocked("QUOTE_NOT_MATCH")
        if (not run.get("quote_id") or not run.get("expected_source")
                or run.get("expected_source") == "BO_SO_DA_KHOA"
                or run.get("expected_independent") is not True
                or run.get("expected_total") is None or run.get("diff") is None
                or money(run["diff"]) != "0"):
            raise QuoteBlocked("MISSING_INDEPENDENT_EXPECTED")
        if run.get("request_hash") != request_hash(req) or run.get("source_hash") != sources["source_hash"]:
            raise QuoteBlocked("RUN_SOURCE_MISMATCH")
        if run.get("versions") != sources["versions"] or run.get("target_date") != req.target_date:
            raise QuoteBlocked("RUN_VERSION_OR_DATE_MISMATCH")
        tokens = run.get("tokens", {})
        needed = BASE_TOKENS | (LOAN_TOKENS if req.package_id else frozenset())
        if not needed <= tokens.keys():
            raise QuoteBlocked("MISSING_ENGINE_TOKENS")
        if money(tokens["TOTAL_VND"]) != money(run["expected_total"]):
            raise QuoteBlocked("EXPECTED_MISMATCH")
        engine_payload = {"input": run.get("engine_input"), "versions": run.get("engine_versions"),
                          "tokens": tokens}
        if (not engine_payload["input"] or not engine_payload["versions"]
                or source_hash(engine_payload) != run.get("engine_hash")):
            raise QuoteBlocked("ENGINE_SNAPSHOT_HASH_MISMATCH")
        # Verify exact engine values without deriving any financial amounts.
        exact = {k: money(v) for k, v in tokens.items() if v is not None}
        snapshot = {"version": VERSION, "locked": False, "status": "MATCH",
                    "quote_id": run["quote_id"], "request": asdict(req),
                    "source_hash": sources["source_hash"], "versions": sources["versions"],
                    "engine_hash": run["engine_hash"], "tokens": exact,
                    "identity": {k: sources.get(k) for k in
                                 ("ma_can", "dien_tich", "loai_dien_tich", "huong", "view")},
                    "land_price": money(sources["land_price"]),
                    "valid_from": sources["valid_from"], "valid_to": sources["valid_to"],
                    "gate_refs": {k: gates[k] for k in sorted(REQUIRED_GATES)},
                    "expected_source": run["expected_source"],
                    "computed_at": run.get("computed_at"),
                    "estimate_as_of": run.get("estimate_as_of"),
                    "floating_applicable": run.get("floating_applicable") is True,
                    "prepay_applicable": run.get("prepay_applicable") is True}
        if not snapshot["computed_at"]:
            raise QuoteBlocked("MISSING_COMPUTED_AT")
        return {**snapshot, "snapshot_hash": source_hash(snapshot)}
    except (QuoteBlocked, KeyError, TypeError, AttributeError) as exc:
        return locked(exc if isinstance(exc, QuoteBlocked) else "INVALID_PROVIDER_CONTRACT")

def verify_snapshot(snapshot):
    if snapshot.get("locked") is not False or snapshot.get("status") != "MATCH":
        raise QuoteBlocked("QUOTE_LOCKED")
    body = {k: v for k, v in snapshot.items() if k != "snapshot_hash"}
    if snapshot.get("snapshot_hash") != source_hash(body):
        raise QuoteBlocked("SNAPSHOT_HASH_MISMATCH")
    return snapshot

def pr53_engine_reader(req, *, project, data, lookup_run, verified_date_bridge=None):
    """Actual engine seam. No invocation until date-aware bridge is wired.

    CORE must provide a verified bridge for effective target-date, selected
    layers and independent expected source, and transaction consistency.
    The bridge calls this supplied PR53 engine exactly once and reads its run.
    """
    if verified_date_bridge is None:
        raise QuoteBlocked("PR53_TARGET_DATE_BRIDGE_UNAVAILABLE")
    from ..views.inventory.quote import compute_pr53
    return verified_date_bridge(req, project, data, lookup_run, compute_pr53)
