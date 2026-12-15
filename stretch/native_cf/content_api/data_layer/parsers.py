"""Bounded parsers. All results are candidates, not verified content."""
import csv, io, re, unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json

MAX_BYTES=16*1024*1024
MAX_ROWS=100000

def digest(v):
    return sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def csv_rows(blob):
    if len(blob)>MAX_BYTES:raise ValueError("FILE_TOO_LARGE")
    reader=csv.reader(io.StringIO(blob.decode("utf-8-sig"),newline=""),strict=True)
    header=next(reader,[])
    if not header or any(not h or h!=h.strip() for h in header) or len(header)!=len(set(header)):
        raise ValueError("INVALID_HEADER")
    out=[]
    for line,row in enumerate(reader,2):
        if len(out)>=MAX_ROWS:raise ValueError("ROW_LIMIT")
        if len(row)!=len(header):raise ValueError("COLUMN_COUNT:"+str(line))
        out.append((f"row:{line}",dict(zip(header,row))))
    return tuple(header),out

def decimal_text(value):
    if value=="":return None
    if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?",value):raise ValueError("INVALID_DECIMAL")
    try:d=Decimal(value)
    except InvalidOperation:raise ValueError("INVALID_DECIMAL") from None
    if not d.is_finite():raise ValueError("INVALID_DECIMAL")
    return format(d,"f")

def date_text(value):
    if value=="":return None
    if value=="OPEN_UNTIL_REPLACED":return value
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",value):raise ValueError("INVALID_DATE")
    return date.fromisoformat(value).isoformat()

def normalize(mapping,row):
    values={k:unicodedata.normalize("NFC",v) for k,v in row.items()}
    issues=[]
    for k in mapping.key:
        if not values.get(k,"").strip():issues.append({"severity":"ERROR","code":"MISSING_KEY","field":k})
    for k,fn in [(k,decimal_text) for k in mapping.decimals]+[(k,date_text) for k in mapping.dates]:
        try:values[k]=fn(values[k].strip())
        except (KeyError,ValueError):issues.append({"severity":"ERROR","code":"INVALID_TYPE","field":k})
    for k,allowed in mapping.enums:
        if values.get(k) not in allowed:issues.append({"severity":"ERROR","code":"INVALID_ENUM","field":k})
    for k,v in values.items():
        if k=="kenh_youtube" and isinstance(v,str) and re.fullmatch(r"@[A-Za-z0-9_.-]{1,100}",v):continue
        if isinstance(v,str) and (v.lstrip().startswith(("=","@","\t","\r")) or re.match(r"^[+-](?:\s*[A-Za-z]+\(|\s*\d+\s*\+)",v.lstrip())):
            issues.append({"severity":"ERROR","code":"FORMULA_LIKE","field":k})
    simulated=mapping.simulation or values.get("is_simulated","").lower()=="true" or values.get("nguon_bai")=="DEMO" or values.get("nhom_du_lieu")=="DEMO" or values.get("trang_thai")=="DEMO" or values.get("nguon","").startswith("DEMO")
    source_scope=values.get("du_an") or values.get("du_an_phan_khu","").split(" · ")[0] or mapping.scope
    payload={"source_scope":source_scope,"fields":values,"target":mapping.target,"collection":mapping.collection,"authority":mapping.authority,"is_simulated":simulated,"serve":False}
    if mapping.collection=="FACT":
        payload["claimed_status"]=values.get("trang_thai");payload["verification_status"]="DRAFT"
        if not all(values.get(k) for k in ("nguon_tai_lieu","vi_tri_doan_goc","hash_nguon","noi_dung_du_kien")):issues.append({"severity":"ERROR","code":"MISSING_PROVENANCE"})
        issues.append({"severity":"WARN","code":"ATTESTATION_REQUIRED"})
        if values.get("pham_vi")=="SUBDIVISION":issues.append({"severity":"WARN","code":"SUBDIVISION_MAPPING_REQUIRED"})
    if mapping.dataset.startswith("units_") and values.get("gia_dat_khong_vat") in ("0",None):issues.append({"severity":"WARN","code":"LAND_VALUE_UNCONFIRMED"})
    if mapping.collection=="STYLE":issues.append({"severity":"WARN","code":"MASKING_APPROVAL_REQUIRED"})
    if mapping.collection=="MEDIA":issues.append({"severity":"WARN","code":"OBJECT_LICENSE_UNCONFIRMED"})
    if mapping.dataset=="gate2":
        keys=("diem_hook_3s","diem_noi_dung_cau_truc","diem_giong_brandvoice","diem_seo_hashtag_do_dai","diem_cta_tuong_tac")
        try:
            if sum(Decimal(values[k]) for k in keys)!=Decimal(values["tong_diem"]) or Decimal(values["tong_diem"])!=100:issues.append({"severity":"ERROR","code":"INVALID_GATE_WEIGHT"})
        except (TypeError,ValueError,InvalidOperation):issues.append({"severity":"ERROR","code":"INVALID_GATE_WEIGHT"})
    if mapping.collection=="FINANCIAL_TOKEN":issues.append({"severity":"WARN","code":"FINANCIAL_AUTHORITY_REQUIRED"})
    a,b=values.get("valid_from"),values.get("valid_to")
    if a and b and b!="OPEN_UNTIL_REPLACED" and a>b:issues.append({"severity":"ERROR","code":"INVALID_VALIDITY"})
    return digest([values.get(k) for k in mapping.key]),payload,issues

def markdown_document(blob):
    if len(blob)>MAX_BYTES:raise ValueError("FILE_TOO_LARGE")
    text=blob.decode("utf-8-sig")
    if "\x00" in text:raise ValueError("INVALID_TEXT")
    # Preserve full exact text and heading locators, do not chunk in phase 1.
    return {"text":text,"headings":[{"line":i,"heading":line} for i,line in enumerate(text.splitlines(),1) if re.match(r"^#{1,6} ",line)],"serve":False,"verification_status":"DRAFT"}

def xlsx_rows(blob,sheets):
    from openpyxl import load_workbook
    import zipfile
    if len(blob)>MAX_BYTES:raise ValueError("FILE_TOO_LARGE")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if sum(f.file_size for f in z.infolist())>MAX_BYTES*4:raise ValueError("XLSX_EXPANDED_LIMIT")
    wb=load_workbook(io.BytesIO(blob),read_only=True,data_only=False,keep_links=False)
    try:
        if not sheets or not set(sheets)<=set(wb.sheetnames):raise ValueError("SHEET_NOT_ALLOWED")
        for name in sheets:
            for i,row in enumerate(wb[name].iter_rows(),1):
                if i>MAX_ROWS:raise ValueError("ROW_LIMIT")
                if any(c.data_type=="f" for c in row):raise ValueError("FORMULA_NOT_ALLOWED")
                yield name,i,[c.value for c in row]
    finally:wb.close()

def pdf_candidates(blob):
    from pypdf import PdfReader
    if len(blob)>MAX_BYTES:raise ValueError("FILE_TOO_LARGE")
    reader=PdfReader(io.BytesIO(blob),strict=True)
    if reader.is_encrypted or len(reader.pages)>200:raise ValueError("PDF_NOT_SUPPORTED")
    return [{"locator":f"page:{i}","text":p.extract_text() or "", "verification_status":"DRAFT","serve":False} for i,p in enumerate(reader.pages,1)]
