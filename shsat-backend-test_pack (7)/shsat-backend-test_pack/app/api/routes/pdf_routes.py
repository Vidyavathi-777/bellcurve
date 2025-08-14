from fastapi.middleware.cors import CORSMiddleware
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
import resend, base64, requests, os
from dotenv import load_dotenv

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True
# )


load_dotenv()
resend.api_key = os.getenv("RESEND_API_KEY")

router = APIRouter()

PDFS={
    "parent_guide":"https://shsatguide.com/pdfs/SHSAT-ParentGuide-BCv8.pdf",
    
}

class EmailRequest(BaseModel):
    name: str
    email: EmailStr
    pdf_keys:list[str]


def load_email_template(template_path,name) :
    with open(template_path,"r",encoding="utf-8") as file:
        template = file.read()
    return template.replace("{{name}}",name)

@router.post("/sendpdf/sent")
def send_pdf(data: EmailRequest):
    # try:
    #     pdf_url = "https://shsatguide.com/pdfs/SHSAT-ParentGuide-BCv8.pdf"
    #     pdf_response = requests.get(pdf_url)
    #     encoded_pdf = base64.b64encode(pdf_response.content).decode("utf-8")
    #     html_content = load_email_template("app/email_templates/send_pdf.html",data.name)


    #     response = resend.Emails.send({
    #         "from": os.getenv("SENDER_EMAIL"),
    #         "to": [data.email],
    #         "subject": "Your Free SHSAT Parent Guide is Ready 📚",
    #         "html": html_content,
    #         "attachments": [
    #             {
    #                 "filename": "SHSAT-ParentGuide-BCv8.pdf",
    #                 "content": encoded_pdf,
    #                 "content_type": "application/pdf",
    #             }
    #         ]
    #     })
    try:
        html_content = load_email_template("app/email_templates/send_pdf.html",data.name)
        attachments=[]

        for key in data.pdf_keys:
            if key not in PDFS:
                raise HTTPException(status_code=400, detail=f"Invalid PDF key: {key}")
            pdf_url = PDFS[key]
            pdf_response = requests.get(pdf_url)
            encoded_pdf =  base64.b64encode(pdf_response.content).decode("utf-8")
            filename = os.path.basename(pdf_url)
            attachments.append({
                "filename":filename,
                "content":encoded_pdf,
                "content_type":"application/pdf"
            })

        if not attachments:
            raise HTTPException(status_code=400,detail="No valid PDFs Selected")
        
        response = resend.Emails.send({
            "from": os.getenv("SENDER_EMAIL"),
            "to":[data.email],
            "subject":"Your Free SHSAT PDF  📚",
            "html":html_content,
            "attachments":attachments
        })

        return {"message": "Email sent successfully", "response": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
