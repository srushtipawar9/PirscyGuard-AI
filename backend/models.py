# ============================================================
# PiracyGuard AI - Pydantic Models
# File: backend/models.py
# Purpose: Request and Response data models
# Author: PiracyGuard AI Team
# Version: 2.0
# ============================================================

from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime

class CreateLicense(BaseModel):
    email:        str
    hardware_id:  str
    software_key: str
    license_type: str = "standard"
    payment_id:   str
    amount_paid:  int = 999

class ValidateLicense(BaseModel):
    license_id:   str
    hardware_id:  str
    software_key: str

class HeartbeatRequest(BaseModel):
    license_id:  str
    hardware_id: str
    timestamp:   int

class RevokeRequest(BaseModel):
    license_id: str
    admin_key:  str

class PredictRequest(BaseModel):
    hardware_id:           str
    cracked_file_detected: int = 0
    license_invalid:       int = 0
    hardware_id_match:     int = 1
    debugger_detected:     int = 0
    multiple_instances:    int = 0
    failed_activations:    int = 0
    payment_verified:      int = 1
    ip_address:            Optional[str] = None  # Added for geolocation simulation

class PredictionResponse(BaseModel):
    is_piracy:    bool
    piracy_score: float
    action:       str
    result:       str
    confidence:   float
    location:     Optional[Dict[str, Any]] = None  # Added for threat map
    alert_id:     Optional[int] = None

class LicenseResponse(BaseModel):
    license_id:   str
    email:        str
    license_type: str
    created_at:   str
    expires_at:   str
    days_valid:   int
    features:     Dict[str, Any]

class ValidateResponse(BaseModel):
    valid:          bool
    reason:         Optional[str] = None
    license_type:   Optional[str] = None
    email:          Optional[str] = None
    days_remaining: Optional[int] = None
    expires_at:     Optional[str] = None
    features:       Optional[Dict[str, Any]] = None

class HeartbeatResponse(BaseModel):
    active: bool
    reason: Optional[str] = None

class HealthResponse(BaseModel):
    status:       str
    timestamp:    str
    version:      str
    service:      str
    model_loaded: bool

class StatsResponse(BaseModel):
    total_licenses:    int
    active_licenses:   int
    revoked_licenses:  int
    timestamp:         str

