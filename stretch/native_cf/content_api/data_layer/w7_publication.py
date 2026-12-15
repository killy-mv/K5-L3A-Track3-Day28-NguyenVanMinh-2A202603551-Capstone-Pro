"""Manual publication and feedback fixture projections; no network calls."""
from dataclasses import dataclass, replace
from datetime import datetime
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Receipt:
    project: str
    variant: str
    revision: int
    target: str
    url: str
    actor: str
    at: datetime
    status: str = 'PUBLISHED'
    recall_reason: str = ''
    recall_actor: str = ''
    recall_at: datetime | None = None
    evidence: str = ''

    @property
    def key(self):
        return self.project, self.variant, self.revision, self.target


def record_manual(receipts, receipt, *, authorized, freshness_error):
    existing = receipts.get(receipt.key)
    if not authorized:
        raise ValueError('FORBIDDEN')
    if existing:
        if existing.url != receipt.url:
            raise ValueError('PUBLICATION_CONFLICT')
        return existing
    if freshness_error:
        raise ValueError(freshness_error)
    url = urlsplit(receipt.url)
    if url.scheme not in {'http','https'} or not url.hostname or url.username or url.password or receipt.at.utcoffset() is None or receipt.revision < 1 or not all(receipt.key) or not receipt.actor or receipt.status != 'PUBLISHED':
        raise ValueError('INVALID_RECEIPT')
    receipts[receipt.key] = receipt
    return receipt


def confirm_recall(receipt, *, leader, actor, at, reason, evidence, needs_recall):
    if not leader:
        raise ValueError('FORBIDDEN')
    if receipt.status == 'REMOVED':
        return receipt
    if not needs_recall or not all((actor, reason.strip(), evidence.strip())) or at.utcoffset() is None or at < receipt.at:
        raise ValueError('INVALID_RECALL')
    return replace(receipt,status='REMOVED',recall_actor=actor,recall_reason=reason,recall_at=at,evidence=evidence)


def calendar_status(o1, variant, schedule, receipt=None):
    if receipt is not None:
        return 'DA_DANG'
    if schedule == 'CANCELLED' or o1 == 'CANCELLED':
        return 'HUY'
    if variant in {'NEEDS_FIX','ARCHIVED','NEEDS_RECALL'}:
        return 'HET_HIEU_LUC'
    if schedule in {'WAITING','REMINDED'}:
        return 'LICH_HEN'
    if variant == 'APPROVED':
        return 'DA_DUYET'
    return 'KE_HOACH'


def schedule_tick(status, *, hold, fresh, due, reminder_due):
    if status not in {'WAITING','REMINDED'}:
        return status
    if due:
        return 'CANCELLED' if hold or not fresh else 'MISSED'
    if not hold and fresh and reminder_due and status == 'WAITING':
        return 'REMINDED'
    return status


def progress(required_targets, receipts):
    required = set(required_targets)
    completed = {r.key for r in receipts if r.status in {'PUBLISHED','REMOVED'}} & required
    return len(completed), len(required), bool(required) and completed == required


@dataclass(frozen=True)
class Metric:
    publication_key: tuple
    date: str
    source: str
    version: int
    value: int | None
    actual: bool
    verified: bool
    utm: str = ''
    name: str = 'views'

    @property
    def key(self):
        return self.publication_key,self.date,self.source,self.name


def upsert_metric(store, metric, receipts):
    if metric.publication_key not in receipts or not metric.source or metric.version < 1 or (metric.value is not None and metric.value < 0):
        raise ValueError('INVALID_METRIC')
    old = store.get(metric.key)
    if old and old.version >= metric.version:
        if old.version == metric.version and old != metric:
            raise ValueError('METRIC_VERSION_CONFLICT')
        return old
    store[metric.key] = metric
    return metric


def planning_metrics(store):
    return tuple(m for m in store.values() if m.actual and m.verified and m.value is not None)


def crm_deposit_intent(*, project, lead_project, lead_id, unit_id, confirmation_id, leader):
    if not leader or project != lead_project or not all((project,lead_id,unit_id,confirmation_id)):
        raise ValueError('DEPOSIT_NOT_AUTHORIZED')
    return ('CONFIRMED_DEPOSIT',project,lead_id,unit_id,confirmation_id)


MANUAL_RECEIPT_SCHEMA = 'manual-publication-v1'


def manual_receipt_idempotency_key(binding):
    from .parsers import digest
    required={'project_id','post_id','job_id','job_revision','version_id','artifact_id','revision','artifact_hash','content_hash','variant','platform'}
    if not isinstance(binding,dict) or set(binding)!=required:raise ValueError('PUBLICATION_BINDING_INVALID')
    return digest({'schema_version':MANUAL_RECEIPT_SCHEMA,'binding':binding})


def manual_receipt_hash(receipt):
    from .parsers import digest
    if not isinstance(receipt,dict) or 'receipt_hash' not in receipt:raise ValueError('PUBLICATION_RECEIPT_INVALID')
    return digest({k:v for k,v in receipt.items() if k!='receipt_hash'})


def verify_manual_receipt(receipt,binding=None):
    from urllib.parse import urlsplit
    from datetime import datetime
    required={'schema_version','receipt_id','event_id','receipt_hash','project_id','artifact_id','artifact_revision',
        'artifact_hash','content_hash','variant','platform','url','published_at','actor_id','job_id',
        'job_revision','ruleset_version','policy_version','policy_approval_ref'}
    if not isinstance(receipt,dict) or set(receipt)!=required:return False
    try:
        if receipt['schema_version']!=MANUAL_RECEIPT_SCHEMA:return False
        if type(receipt['project_id']) is not int or receipt['project_id']<1:return False
        if type(receipt['artifact_revision']) is not int or receipt['artifact_revision']<1:return False
        if type(receipt['job_revision']) is not int or receipt['job_revision']<1:return False
        if type(receipt['actor_id']) is not int or receipt['actor_id']<1:return False
        if receipt['variant'] not in ('A','B'):return False
        if not isinstance(receipt['job_id'],str) or not receipt['job_id']:return False
        for key in ('artifact_hash','content_hash','ruleset_version','policy_version','policy_approval_ref'):
            value=receipt[key]
            if not isinstance(value,str) or len(value)!=64 or any(c not in '0123456789abcdef' for c in value):return False
        if receipt['artifact_hash']!=receipt['content_hash']:return False
        from ..parallel.writer.identity import artifact_id
        current = artifact_id(receipt['job_id'], receipt['job_revision'], receipt['platform'], receipt['variant'])
        # Historical receipts retain their original hash. Legacy identities were
        # only unambiguous for FB_FANPAGE; newly recorded receipts use the surface.
        legacy = f"w5:{receipt['job_id']}:{receipt['job_revision']}:{receipt['variant']}"
        if receipt['artifact_id'] != current and not (receipt['platform'] == 'FB_FANPAGE' and receipt['artifact_id'] == legacy):return False
        if not isinstance(receipt['url'],str) or len(receipt['url'])>1000:return False
        url=urlsplit(receipt['url'])
        if url.scheme!='https' or not url.hostname or url.username or url.password:return False
        if datetime.fromisoformat(receipt['published_at']).utcoffset() is None:return False
        if not isinstance(receipt['receipt_id'],str) or not isinstance(receipt['event_id'],str):return False
        if binding is not None:
            idem=manual_receipt_idempotency_key(binding)
            if receipt['receipt_id']!='manual-publication:'+idem or receipt['event_id']!='publication-confirmed:'+idem:return False
            if (receipt['project_id'],receipt['artifact_id'],receipt['artifact_revision'],receipt['artifact_hash'],receipt['content_hash'],receipt['variant'],receipt['platform'],receipt['job_id'],receipt['job_revision']) != (
                binding['project_id'],binding['artifact_id'],binding['revision'],binding['artifact_hash'],binding['content_hash'],binding['variant'],binding['platform'],binding['job_id'],binding['job_revision']):return False
        return receipt['receipt_hash']==manual_receipt_hash(receipt)
    except (ValueError,TypeError,KeyError):return False


def manual_publication_event_hash(receipt,binding,leader_approval,schedule_id,actor_id,publication_id,confirmed_at):
    from .parsers import digest
    if not isinstance(confirmed_at,str) or not confirmed_at:raise ValueError('PUBLICATION_EVENT_TIME')
    return digest({'schema_version':'manual-publication-confirmation-event-v1','receipt':receipt,
        'binding':binding,'leader_approval':leader_approval,'schedule_id':schedule_id,
        'actor_id':actor_id,'publication_id':publication_id,'confirmed_at':confirmed_at})


def manual_recall_event_hash(event):
    from .parsers import digest
    if not isinstance(event,dict):raise ValueError('PUBLICATION_RECALL_INVALID')
    return digest(event)


def manual_publication_status(*,confirmation_exists,receipt_valid=True,projection_exists=True,projection_valid=True,recalled=False,stale=False,legacy_projection=False):
    if not confirmation_exists:return 'UNVERIFIED' if legacy_projection else 'NOT_CONFIRMED'
    if not receipt_valid:return 'MISMATCH'
    if recalled:return 'REMOVED'
    if not projection_exists or not projection_valid:return 'NEEDS_RECEIPT'
    if stale:return 'NEEDS_RECALL'
    return 'PUBLISHED'


def manual_publication_projection(receipt,status):
    """REVIEW's hashed read-only SocialPublication projection."""
    if not verify_manual_receipt(receipt) or status not in ('PUBLISHED','REMOVED'):
        raise ValueError('PUBLICATION_RECEIPT_INVALID')
    value={'receipt_id':receipt['receipt_id'],'project_id':receipt['project_id'],
        'artifact_id':receipt['artifact_id'],'revision':receipt['artifact_revision'],
        'content_hash':receipt['content_hash'],'variant':receipt['variant'],'platform':receipt['platform'],
        'url':receipt['url'],'actor_id':receipt['actor_id'],'timestamp':receipt['published_at'],
        'source':'MANUAL','status':status,'receipt_hash':''}
    value['receipt_hash']=manual_receipt_hash(value)
    return value
