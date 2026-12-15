"""Import provenance never confers verification or crosses demo boundaries."""
import hashlib
import json


def source_hash(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def provenance_error(project, data: dict) -> str | None:
    if any(key in data for key in ('isVerified', 'verifiedAt', 'verifiedBy', 'is_verified')):
        return 'Xác thực phải qua quy trình duyệt nguồn, không nhận từ form/import.'
    group = data.get('dataGroup')
    expected = 'DEMO' if project.is_simulated else 'THAT'
    if group is not None and group != expected:
        return f'nhom_du_lieu: dự án chỉ nhận {expected}.'
    if 'isSimulated' in data and (not isinstance(data['isSimulated'], bool) or data['isSimulated'] != project.is_simulated):
        return 'isSimulated phải khớp loại dữ liệu của dự án.'
    return None


def unverified_metadata(project, data: dict, reference: str) -> dict:
    return {'is_simulated': project.is_simulated, 'source_reference': reference,
            'source_version': source_hash(data), 'is_verified': False,
            'verified_at': None, 'verified_by_id': None}


def refresh_source_version(instance) -> None:
    ignored = {'id', 'version', 'created_at', 'updated_at', 'source_version', 'is_verified', 'verified_at', 'verified_by'}
    data = {field.name: getattr(instance, field.attname) for field in instance._meta.concrete_fields if field.name not in ignored}
    instance.source_version = source_hash(data)
    instance.is_verified = False
    instance.verified_at = None
    instance.verified_by_id = None
