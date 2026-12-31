import hashlib
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from .config import settings
from .db import Base, engine, get_db
from .models import Case, Evidence
from .schemas import CaseCreate, CaseOut
from .security import require_api_key

Base.metadata.create_all(bind=engine)
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app = FastAPI(title="DARK TikTok Shield", version="0.1.0")

@app.get("/health")
def health():
    return {"status": "ok", "service": "DARK TikTok Shield"}

@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse(Path(__file__).parent.joinpath("static/index.html").read_text(encoding="utf-8"))

@app.get("/api/cases", response_model=list[CaseOut], dependencies=[Depends(require_api_key)])
def list_cases(db: Session = Depends(get_db)):
    return db.query(Case).order_by(Case.created_at.desc()).all()

@app.post("/api/cases", response_model=CaseOut, dependencies=[Depends(require_api_key)])
def create_case(payload: CaseCreate, db: Session = Depends(get_db)):
    case = Case(**payload.model_dump(mode="json"))
    db.add(case); db.commit(); db.refresh(case)
    return case

@app.post("/api/cases/{case_id}/evidence", dependencies=[Depends(require_api_key)])
async def upload_evidence(case_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    case = db.get(Case, case_id)
    if not case: raise HTTPException(404, "Case not found")
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024: raise HTTPException(413, "File too large")
    mime = file.content_type or ""
    if mime not in {"image/png", "image/jpeg", "application/pdf", "text/plain"}:
        raise HTTPException(415, "Only PNG, JPEG, PDF and TXT are accepted")
    digest = hashlib.sha256(data).hexdigest()
    name = Path(file.filename or "evidence").name.replace("/", "_").replace(chr(92), "_")
    stored = f"{case_id}_{digest[:12]}_{name}"
    dest = Path(settings.upload_dir) / stored
    dest.write_bytes(data)
    item = Evidence(case_id=case_id, filename=name, stored_path=str(dest), mime_type=mime,
                    size_bytes=len(data), sha256=digest)
    db.add(item); db.commit(); db.refresh(item)
    return {"id": item.id, "filename": name, "sha256": digest, "size_bytes": len(data)}

@app.post("/api/cases/{case_id}/pdf", dependencies=[Depends(require_api_key)])
def export_pdf(case_id: int, db: Session = Depends(get_db)):
    case = db.get(Case, case_id)
    if not case: raise HTTPException(404, "Case not found")
    output = Path(settings.upload_dir) / f"case_{case_id}_summary.pdf"
    pdf = canvas.Canvas(str(output), pagesize=A4)
    pdf.setTitle(f"DARK TikTok Shield case {case_id}")
    y = 800
    lines = ["DARK TikTok Shield — Case Summary", f"Case ID: {case.id}",
             f"Type: {case.kind}", f"Target URL: {case.target_url}",
             f"Username: {case.username or '-'}", f"Category: {case.category}",
             f"Status: {case.status}", "", "Owner-provided description:", case.description,
             "", "Evidence manifest:"]
    for line in lines:
        if y < 60: pdf.showPage(); y = 800
        pdf.drawString(45, y, str(line)[:110]); y -= 18
    for ev in case.evidence:
        if y < 60: pdf.showPage(); y = 800
        pdf.drawString(55, y, f"{ev.filename} | SHA-256: {ev.sha256}"); y -= 16
    pdf.save()
    return FileResponse(output, media_type="application/pdf", filename=output.name)
