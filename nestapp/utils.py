# utils.py
import qrcode
import base64
from io import BytesIO

def generate_upi_qr_code(amount):
    # Create a QR code for the amount
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(f"upi://pay?am={amount}&cu=INR")  # Add UPI URL with amount
    qr.make(fit=True)

    # Create an image from the QR code instance
    img = qr.make_image(fill_color="black", back_color="white")

    # Save the image to a BytesIO object
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    
    # Encode the image to base64
    qr_code_base64 = base64.b64encode(buffered.getvalue()).decode()

    # Return the base64 string
    return f"data:image/png;base64,{qr_code_base64}"

# utils.py

from .models import Notification

def create_notification(user, message):
    Notification.objects.create(user=user, message=message)
