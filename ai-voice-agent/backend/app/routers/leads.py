"""
Leads Management API Router (CRM & Lead Qualification)
"""
import io
import csv
import logging
from typing import List
from fastapi import APIRouter, HTTPException, Response

try:
    from ..models.schemas import LeadCreate, LeadUpdate, LeadResponse
    from ..services import SupabaseService
except ImportError:
    from backend.app.models.schemas import LeadCreate, LeadUpdate, LeadResponse
    from backend.app.services import SupabaseService

logger = logging.getLogger("leads_router")
router = APIRouter(prefix="/api/leads", tags=["Leads CRM"])

@router.get("", response_model=List[LeadResponse])
def list_leads():
    """Retrieve all captured leads from Supabase / Database."""
    leads = SupabaseService.get_leads()
    return leads

@router.post("", response_model=LeadResponse)
def create_lead(lead: LeadCreate):
    """Manually add or register a new lead."""
    saved = SupabaseService.save_lead(lead.model_dump())
    return saved

@router.put("/{lead_id}", response_model=LeadResponse)
def update_lead(lead_id: str, updates: LeadUpdate):
    """Update lead status, score, notes, or contact info."""
    updated = SupabaseService.update_lead(lead_id, updates.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Lead not found")
    return updated

@router.delete("/{lead_id}")
def delete_lead(lead_id: str):
    """Delete a lead record."""
    success = SupabaseService.delete_lead(lead_id)
    if not success:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"status": "success", "message": f"Lead {lead_id} deleted successfully."}

@router.get("/export/csv")
def export_leads_csv():
    """Export all leads into a downloadable CSV file."""
    leads = SupabaseService.get_leads()
    output = io.StringIO()
    writer = csv.writer(output)

    # Header row
    writer.writerow(["ID", "Name", "Email", "Phone", "Company", "Requirement", "Budget", "Urgency", "Status", "Score", "Notes", "Created At"])

    for l in leads:
        writer.writerow([
            l.get("id", ""),
            l.get("name", ""),
            l.get("email", ""),
            l.get("phone", ""),
            l.get("company", ""),
            l.get("requirement", ""),
            l.get("budget", ""),
            l.get("urgency", ""),
            l.get("status", ""),
            l.get("qualification_score", 0),
            l.get("notes", ""),
            l.get("created_at", "")
        ])

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads_export.csv"}
    )
