from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv
from bson import ObjectId
from .models import DemoRequestCreate, DemoRequestResponse, UserRole
from .database import db
from .auth import check_admin_permission

load_dotenv()

router = APIRouter(prefix="/api", tags=["demo"])

# Email configuration from .env
SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
ABBAS_EMAIL = os.getenv("ABBAS_EMAIL")

def send_email(to_email: str, subject: str, html_body: str):
    """Send email using Gmail SMTP"""
    try:
        msg = MIMEMultipart('alternative')
        msg['From'] = SMTP_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject
        
        html_part = MIMEText(html_body, 'html')
        msg.attach(html_part)
        
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.send_message(msg)
            
        return True
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        return False

def create_abbas_email(demo_data: dict) -> str:
    """Create email HTML for Abbas"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
            .content {{ background: #f9fafb; padding: 30px; border-radius: 0 0 10px 10px; }}
            .info-row {{ margin: 15px 0; padding: 15px; background: white; border-radius: 8px; border-left: 4px solid #3b82f6; }}
            .label {{ font-weight: bold; color: #1e40af; }}
            .footer {{ text-align: center; margin-top: 30px; color: #6b7280; font-size: 14px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🚀 New Demo Request</h1>
                <p>A potential client is interested in BuySellOS!</p>
            </div>
            <div class="content">
                <div class="info-row">
                    <span class="label">Name:</span> {demo_data.get('full_name', 'N/A')}
                </div>
                <div class="info-row">
                    <span class="label">Email:</span> {demo_data.get('email', 'N/A')}
                </div>
                <div class="info-row">
                    <span class="label">Company:</span> {demo_data.get('company', 'Not provided')}
                </div>
                <div class="info-row">
                    <span class="label">Preferred Date:</span> {demo_data.get('preferred_date', 'Not specified')}
                </div>
                <div class="info-row">
                    <span class="label">Preferred Time:</span> {demo_data.get('preferred_time', 'Not specified')} {demo_data.get('timezone', '')}
                </div>
                <div class="info-row">
                    <span class="label">Message:</span><br>
                    {demo_data.get('message', 'No additional message')}
                </div>
                <div class="footer">
                    <p><strong>Action Required:</strong> Contact this lead within 24 hours!</p>
                    <p>Requested on: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

def create_client_email(client_name: str) -> str:
    """Create confirmation email HTML for client"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
            .content {{ background: #f9fafb; padding: 30px; border-radius: 0 0 10px 10px; }}
            .success-box {{ background: #dbeafe; border-left: 4px solid #3b82f6; padding: 20px; margin: 20px 0; border-radius: 8px; }}
            .features {{ margin: 25px 0; }}
            .feature {{ display: flex; align-items: center; margin: 15px 0; padding: 15px; background: white; border-radius: 8px; }}
            .icon {{ font-size: 24px; margin-right: 15px; }}
            .footer {{ text-align: center; margin-top: 30px; color: #6b7280; font-size: 14px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>✅ Demo Request Received!</h1>
                <p>Thank you for your interest in BuySellOS</p>
            </div>
            <div class="content">
                <p>Hi {client_name},</p>
                
                <div class="success-box">
                    <strong>🎉 Your demo request has been successfully submitted!</strong>
                    <p style="margin: 10px 0 0 0;">We'll contact you within 24 hours to confirm your personalized demo and answer any questions.</p>
                </div>
                
                <h3 style="color: #1e40af; margin-top: 30px;">What to Expect:</h3>
                <div class="features">
                    <div class="feature">
                        <span class="icon">🤖</span>
                        <span><strong>AI-Powered Automation:</strong> See how our agents call, transcribe, and qualify sellers autonomously</span>
                    </div>
                    <div class="feature">
                        <span class="icon">📊</span>
                        <span><strong>Real-Time Dashboard:</strong> Monitor all your leads and calls in one place</span>
                    </div>
                    <div class="feature">
                        <span class="icon">🚀</span>
                        <span><strong>Seamless Integration:</strong> Learn how we can transform your automotive process</span>
                    </div>
                </div>
                
                <p style="margin-top: 30px;">If you have any immediate questions, feel free to reply to this email.</p>
                
                <div class="footer">
                    <p><strong>BuySellOS</strong></p>
                    <p>Autonomous Car Sourcing & Sales Platform</p>
                    <p style="margin-top: 15px; font-size: 12px;">This is an automated confirmation email.</p>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

@router.post("/demo-request")
async def create_demo_request(demo_request: DemoRequestCreate):
    """
    Submit a demo request and send notification emails
    """
    try:
        demo_collection = db["demo_requests"]
        
        # Prepare demo request data
        demo_data = demo_request.dict()
        demo_data["status"] = "pending"
        demo_data["created_at"] = datetime.now()
        
        # Insert into database
        result = demo_collection.insert_one(demo_data)
        demo_data["_id"] = str(result.inserted_id)
        
        # Send email to Abbas
        abbas_subject = f"🚀 New Demo Request from {demo_data['full_name']}"
        abbas_email_sent = send_email(
            ABBAS_EMAIL,
            abbas_subject,
            create_abbas_email(demo_data)
        )
        
        # Send confirmation email to client
        client_subject = "Demo Request Received - BuySellOS"
        client_email_sent = send_email(
            demo_data['email'],
            client_subject,
            create_client_email(demo_data['full_name'])
        )
        
        if not abbas_email_sent or not client_email_sent:
            print("Warning: One or more emails failed to send")
        
        return {
            "success": True,
            "message": "Demo request submitted successfully! Check your email for confirmation.",
            "id": demo_data["_id"]
        }
        
    except Exception as e:
        print(f"Error creating demo request: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to submit demo request: {str(e)}"
        )

@router.get("/demo-requests")
async def get_demo_requests(current_user: dict = Depends(check_admin_permission(UserRole.ADMIN))):
    """
    Get all demo requests (Admin only)
    """
    try:
        demo_collection = db["demo_requests"]
        
        demos = list(demo_collection.find().sort("created_at", -1))
        
        # Convert ObjectId to string
        for demo in demos:
            demo["_id"] = str(demo["_id"])
            
        return demos
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch demo requests: {str(e)}"
        )

@router.patch("/demo-requests/{id}/status")
async def update_demo_request_status(
    id: str,
    status: str,
    current_user: dict = Depends(check_admin_permission(UserRole.ADMIN))
):
    """
    Update the status of a demo request (Admin only)
    """
    valid_statuses = ["pending", "contacted", "completed", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )
    try:
        demo_collection = db["demo_requests"]
        result = demo_collection.update_one(
            {"_id": ObjectId(id)},
            {"$set": {"status": status, "updated_at": datetime.now()}}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Demo request not found")
        return {"success": True, "id": id, "status": status}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update demo request status: {str(e)}"
        )
