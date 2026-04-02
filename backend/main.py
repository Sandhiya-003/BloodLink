from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
import models, schemas
from database import engine, get_db, SessionLocal
from math import radians, sin, cos, sqrt, atan2
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import threading
from datetime import datetime

# Create all tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="BloodLink API", version="1.0.0")

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Email Config
EMAIL_ADDRESS = "jerken580@gmail.com"
EMAIL_PASSWORD = "lajo xbfq xlzp kvlc"

def send_email(to_email, donor_name, blood_type, hospital_name, request_id, donor_id):
    subject = f"Urgent Blood Request - {blood_type} Needed"
    body = f"""
    Dear {donor_name},

    A hospital near you urgently needs {blood_type} blood.
    Hospital: {hospital_name}

    Please respond immediately:

    Accept: http://localhost:8000/response?request_id={request_id}&donor_id={donor_id}&response=accepted
    Decline: http://localhost:8000/response?request_id={request_id}&donor_id={donor_id}&response=declined

    If you do not respond within 5 minutes, the next nearest donor will be contacted.

    Thank you for saving a life.
    BloodLink Team
    """
    msg = MIMEMultipart()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.sendmail(EMAIL_ADDRESS, to_email, msg.as_string())
            print(f"Email sent to {to_email}")
    except Exception as e:
        print(f"Email failed: {e}")


def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c


def find_and_contact_donor(request_id: int, db: Session, already_contacted: list = []):
    try:
        request = db.query(models.BloodRequest).filter(
            models.BloodRequest.id == request_id
        ).first()

        if not request or request.status in ["fulfilled", "matched"]:
            return

        donors = db.query(models.Donor).filter(
            models.Donor.blood_type == request.blood_type,
            models.Donor.is_available == True,
            models.Donor.has_recent_illness == False,
            models.Donor.id.notin_(already_contacted)
        ).all()

        if not donors:
            print(f"No more available donors for request {request_id}")
            request.status = "no_donors_found"
            db.commit()
            return

        donors_with_distance = []
        for donor in donors:
            distance = calculate_distance(
                request.latitude, request.longitude,
                donor.latitude, donor.longitude
            )
            donors_with_distance.append((donor, distance))

        donors_with_distance.sort(key=lambda x: x[1])
        nearest_donor, distance = donors_with_distance[0]

        existing = db.query(models.DonorResponse).filter(
            models.DonorResponse.request_id == request_id,
            models.DonorResponse.donor_id == nearest_donor.id
        ).first()

        if not existing:
            donor_response = models.DonorResponse(
                request_id=request_id,
                donor_id=nearest_donor.id,
                response="no_response"
            )
            db.add(donor_response)
            db.commit()

        send_email(
            to_email=nearest_donor.email,
            donor_name=nearest_donor.name,
            blood_type=request.blood_type,
            hospital_name=request.hospital_name,
            request_id=request_id,
            donor_id=nearest_donor.id
        )

        print(f"Contacted {nearest_donor.name}, {distance:.2f} km away")

        def escalate():
            import time
            time.sleep(300)
            fresh_db = SessionLocal()
            try:
                response_record = fresh_db.query(models.DonorResponse).filter(
                    models.DonorResponse.request_id == request_id,
                    models.DonorResponse.donor_id == nearest_donor.id
                ).first()
                current_request = fresh_db.query(models.BloodRequest).filter(
                    models.BloodRequest.id == request_id
                ).first()
                if (response_record and
                    response_record.response == "no_response" and
                    current_request and
                    current_request.status not in ["matched", "fulfilled"]):
                    print(f"No response from {nearest_donor.name} after 5 mins. Escalating...")
                    response_record.response = "no_response_escalated"
                    fresh_db.commit()
                    contacted = [
                        r.donor_id for r in fresh_db.query(models.DonorResponse).filter(
                            models.DonorResponse.request_id == request_id
                        ).all()
                    ]
                    find_and_contact_donor(request_id, fresh_db, contacted)
            finally:
                fresh_db.close()

        escalation_thread = threading.Thread(target=escalate, daemon=True)
        escalation_thread.start()

    except Exception as e:
        print(f"Error in find_and_contact_donor: {e}")
    finally:
        db.close()


# Health Check
@app.get("/")
def root():
    return {"message": "BloodLink API is running"}


# Page Routes
@app.get("/home")
def home_page():
    return FileResponse("../frontend/index.html")

@app.get("/donor")
def donor_page():
    return FileResponse("../frontend/donor.html")

@app.get("/hospital")
def hospital_page():
    return FileResponse("../frontend/hospital.html")

@app.get("/response")
def response_page():
    return FileResponse("../frontend/response.html")

@app.get("/dashboard")
def dashboard_page():
    return FileResponse("../frontend/dashboard.html")


# Donor Routes
@app.post("/donors/register", response_model=schemas.DonorOut)
def register_donor(donor: schemas.DonorCreate, db: Session = Depends(get_db)):
    existing = db.query(models.Donor).filter(
        models.Donor.phone == donor.phone
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    new_donor = models.Donor(**donor.dict())
    db.add(new_donor)
    db.commit()
    db.refresh(new_donor)
    return new_donor


@app.post("/donors/login")
def login_donor(credentials: schemas.DonorLogin, db: Session = Depends(get_db)):
    donor = db.query(models.Donor).filter(
        models.Donor.phone == credentials.phone,
        models.Donor.email == credentials.email,
        models.Donor.password == credentials.password
    ).first()
    if not donor:
        raise HTTPException(status_code=401, detail="Invalid phone, email or password")
    return {
        "id": donor.id,
        "name": donor.name,
        "phone": donor.phone,
        "email": donor.email,
        "blood_type": donor.blood_type,
        "is_available": donor.is_available,
        "has_recent_illness": donor.has_recent_illness,
        "last_donated": donor.last_donated
    }


@app.get("/donors/{donor_id}/pending-requests")
def get_pending_requests(donor_id: int, db: Session = Depends(get_db)):
    donor = db.query(models.Donor).filter(models.Donor.id == donor_id).first()
    if not donor:
        raise HTTPException(status_code=404, detail="Donor not found")
    pending = db.query(models.DonorResponse).filter(
        models.DonorResponse.donor_id == donor_id,
        models.DonorResponse.response == "no_response"
    ).all()
    results = []
    for p in pending:
        request = db.query(models.BloodRequest).filter(
            models.BloodRequest.id == p.request_id,
            models.BloodRequest.status == "pending"
        ).first()
        if request:
            results.append({
                "request_id": request.id,
                "hospital_name": request.hospital_name,
                "hospital_phone": request.hospital_phone,
                "blood_type": request.blood_type,
                "latitude": request.latitude,
                "longitude": request.longitude,
                "created_at": str(request.created_at)
            })
    return results


@app.get("/donors", response_model=List[schemas.DonorOut])
def get_all_donors(db: Session = Depends(get_db)):
    return db.query(models.Donor).all()


@app.get("/donors/{donor_id}", response_model=schemas.DonorOut)
def get_donor(donor_id: int, db: Session = Depends(get_db)):
    donor = db.query(models.Donor).filter(models.Donor.id == donor_id).first()
    if not donor:
        raise HTTPException(status_code=404, detail="Donor not found")
    return donor


@app.put("/donors/{donor_id}", response_model=schemas.DonorOut)
def update_donor(donor_id: int, updates: schemas.DonorUpdate,
                 db: Session = Depends(get_db)):
    donor = db.query(models.Donor).filter(models.Donor.id == donor_id).first()
    if not donor:
        raise HTTPException(status_code=404, detail="Donor not found")
    for key, value in updates.dict(exclude_unset=True).items():
        setattr(donor, key, value)
    db.commit()
    db.refresh(donor)
    return donor


# Blood Request Routes
@app.post("/requests/create", response_model=schemas.BloodRequestOut)
def create_blood_request(
    request: schemas.BloodRequestCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    new_request = models.BloodRequest(**request.dict())
    db.add(new_request)
    db.commit()
    db.refresh(new_request)
    background_tasks.add_task(
        find_and_contact_donor, new_request.id, SessionLocal()
    )
    return new_request


@app.get("/requests", response_model=List[schemas.BloodRequestOut])
def get_all_requests(db: Session = Depends(get_db)):
    return db.query(models.BloodRequest).all()


@app.get("/requests/{request_id}", response_model=schemas.BloodRequestOut)
def get_request(request_id: int, db: Session = Depends(get_db)):
    request = db.query(models.BloodRequest).filter(
        models.BloodRequest.id == request_id
    ).first()
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    return request


# Donor Response Route
@app.get("/respond")
def donor_respond(
    request_id: int,
    donor_id: int,
    response: str,
    db: Session = Depends(get_db)
):
    donor_response = db.query(models.DonorResponse).filter(
        models.DonorResponse.request_id == request_id,
        models.DonorResponse.donor_id == donor_id
    ).first()
    if not donor_response:
        raise HTTPException(status_code=404, detail="Response record not found")
    donor_response.response = response
    if response == "accepted":
        request = db.query(models.BloodRequest).filter(
            models.BloodRequest.id == request_id
        ).first()
        if request:
            request.status = "matched"
            request.matched_donor_id = donor_id
    elif response == "declined":
        already_contacted = [
            r.donor_id for r in db.query(models.DonorResponse).filter(
                models.DonorResponse.request_id == request_id
            ).all()
        ]
        find_and_contact_donor(request_id, SessionLocal(), already_contacted)
    db.commit()
    return {"message": f"Response '{response}' recorded. Thank you."}


# Static Files (must be last)
app.mount("/static", StaticFiles(directory="../frontend/static"), name="static")