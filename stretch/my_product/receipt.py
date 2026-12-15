"""Adapter CSV policy date -> contract date slot; native source parser."""
from stretch.native_cf.content_api.data_layer.parsers import date_text

def _project(blocks, *, strict):
    out = {"order_id": None, "order_bbox": None, "delivered_date": None,
           "date_bbox": None, "raw_text": [b["text"] for b in blocks], "ask_back": True}
    for block in blocks:
        field, sep, value = block["text"].partition(":")
        if sep and field.strip() == "valid_from":
            if strict:
                try:
                    day = date_text(value.strip())
                except ValueError:
                    continue
                if day == "OPEN_UNTIL_REPLACED":
                    continue
            else:
                day = date_text(value.strip())
            if day is not None:
                out.update(delivered_date=day, date_bbox=block["bbox"], ask_back=False)
                break
    return out

def parse_before(blocks):
    return _project(blocks, strict=False)

def parse(blocks):
    return _project(blocks, strict=True)
