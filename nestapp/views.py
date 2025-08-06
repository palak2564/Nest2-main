from django.contrib.auth import login, authenticate
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .forms import SignupForm, NoteUploadForm, CommentForm, PrintOrderForm
from .models import Note, MyNotes, Notification, Upvote, Order, Profile, DownloadedNotes
from PyPDF2 import PdfReader
from datetime import datetime
from cloudinary import uploader  # Import the uploader module
import qrcode
from io import BytesIO
import base64
import razorpay

def landingpage(request):
    return render(request, 'index.html')

def signup_view(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = SignupForm()
    return render(request, 'signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('landingpage')
        else:
            return render(request, 'login.html', {'error': 'Invalid username or password'})
    return render(request, 'login.html')
from django.contrib import messages  
from django.shortcuts import render, redirect
from .forms import NoteUploadForm  # Ensure correct form import
from .models import Note

@login_required
def upload_note_view(request):
    if request.method == 'POST':
        form = NoteUploadForm(request.POST, request.FILES)
        
        if form.is_valid():
            note = form.save(commit=False)  # Create note instance but don't save yet
            note.uploaded_by = request.user  # Assign current user
            
            # Get the uploaded file
            uploaded_file = request.FILES.get('file')  

            if uploaded_file:  # If file exists, store it
                note.file = uploaded_file  # Save locally in MEDIA folder

            note.save()  # Save to the database
            messages.success(request, "Note uploaded successfully!")
            return redirect('success_page')  # Redirect after successful upload
        else:
            print("Form errors:", form.errors)  # Debugging

    else:
        form = NoteUploadForm()
        
    return render(request, 'upload_note.html', {'form': form})

def success_page(request):
    return render(request, 'success_page.html')

def search_notes_view(request):
    branches = ['CSE', 'ECE', 'ME']  # Replace with actual branches
    semesters = range(1, 9)  # Assuming 8 semesters

    keyword = request.GET.get('keyword', '')
    branch = request.GET.get('branch', '')
    semester = request.GET.get('semester', '')

    notes = Note.objects.filter(is_approved=True)

    if keyword:
        notes = notes.filter(subject__icontains=keyword)

    if branch:
        notes = notes.filter(branch=branch)

    if semester:
        notes = notes.filter(semester=int(semester))

    context = {
        'notes': notes,
        'branches': branches,
        'semesters': semesters,
        'keyword': keyword,
    }

    return render(request, 'search_notes.html', context)
from django.conf import settings
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Note, MyNotes
from .forms import CommentForm

@login_required
def view_note(request, note_id):
    note = get_object_or_404(Note, id=note_id, is_approved=True)

    # Check if the user has already added this note to "My Notes"
    added_to_my_notes = MyNotes.objects.filter(user=request.user, note=note).exists()
    upvote_count = note.upvote_set.count()
    has_upvoted = note.upvote_set.filter(user=request.user).exists()

    # Fix PDF URL for local media files
    pdf_url = f"{settings.MEDIA_URL}{note.file}"  # Corrected

    # Handle comment form submission
    if request.method == 'POST':
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.note = note
            comment.user = request.user
            comment.save()
            return redirect('view_note', note_id=note.id)
    else:
        comment_form = CommentForm()

    comments = note.comments.filter(is_approved=True)

    context = {
        'note': note,
        'added_to_my_notes': added_to_my_notes,
        'pdf_url': pdf_url,
        'upvote_count': upvote_count,
        'has_upvoted': has_upvoted,
        'comment_form': comment_form,
        'comments': comments,
    }
    return render(request, 'view_note.html', context)

@login_required
def downloaded_notes_view(request):
    downloaded_notes = DownloadedNotes.objects.filter(user=request.user)
    return render(request, 'downloaded_notes.html', {'downloaded_notes': downloaded_notes})

@login_required
def my_notes(request):
    notes = MyNotes.objects.filter(user=request.user)
    return render(request, 'my_notes.html', {'notes': notes})

@login_required
def upvote_note(request, note_id):
    note = get_object_or_404(Note, id=note_id)
    Upvote.objects.get_or_create(user=request.user, note=note)
    return redirect('view_note', note_id=note.id)

@login_required
def order_printout(request):
    if request.method == 'POST':
        form = PrintOrderForm(request.POST, request.FILES)
        if form.is_valid():
            # Create order instance but don't save to database yet
            order = form.save(commit=False)
            order.user = request.user  # This fixes the AnonymousUser error

            # Count pages in the PDF
            pdf = request.FILES['pdf_file']
            pdf_reader = PdfReader(pdf)
            order.page_count = len(pdf_reader.pages)

            # Calculate price
            order.calculate_price()
            
            # Save the file temporarily but don't finalize the order
            order.payment_status = 'pending'
            order.save()

            # Determine the redirect based on the payment method
            payment_method = request.POST.get('payment_method')
            if payment_method == 'upi':
                return redirect('order_detail', order_id=order.id)
            else:
                return redirect('order_success')
        else:
            # Handle form errors
            print(form.errors)
    else:
        form = PrintOrderForm()
    
    return render(request, 'order_printout.html', {'form': form})

@login_required
def add_to_my_notes(request, note_id):
    note = get_object_or_404(Note, id=note_id, is_approved=True)
    user = request.user

    # Check if the note is already added to "My Notes"
    if not MyNotes.objects.filter(user=user, note=note).exists():
        MyNotes.objects.create(user=user, note=note)  # Add to My Notes

    return redirect('view_note', note_id=note.id)

def generate_upi_qr_code(amount):
    recipient_upi = "8962868976@okbizaxis"  # Fixed recipient UPI ID
    upi_url = f"upi://pay?pa={recipient_upi}&am={amount}&cu=INR"
    
    # Create a QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(upi_url)
    qr.make(fit=True)

    # Create an image from the QR code instance
    img = qr.make_image(fill_color="black", back_color="white")

    # Save the QR code image to a BytesIO object
    img_io = BytesIO()
    img.save(img_io, format='PNG')
    img_io.seek(0)

    # Encode the image in base64
    qr_code_base64 = base64.b64encode(img_io.getvalue()).decode('utf-8')

    return qr_code_base64  # Return the base64 string of the QR code

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    # Generate the QR code using the order amount
    #qr_code_base64 = generate_upi_qr_code(order.price)  # Generate the QR code with the amount

    # Render the order details page with the QR code
    return render(request, 'order_detail.html', {'order': order})

def order_success(request):
    return render(request, 'order_success.html')

@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, 'my_orders.html', {'orders': orders})

import qrcode
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from io import BytesIO

@login_required
def upi_payment(request, order_id):
    try:
        # Fetch the order 
        order = Order.objects.get(id=order_id)

        # Ensure the order belongs to the current user
        if order.user != request.user:
            return HttpResponse("Unauthorized access", status=403)

        # Generate UPI payment URL
        upi_url = f"upi://pay?pa=8962868976@okbizaxis&am={order.price:.2f}&cu=INR"

        # Generate QR code
        qr = qrcode.make(upi_url)

        # Save image to BytesIO
        img_io = BytesIO()
        qr.save(img_io, format="PNG")
        img_io.seek(0)

        # Return the image directly
        return HttpResponse(img_io.getvalue(), content_type="image/png")

    except Order.DoesNotExist:
        return HttpResponse("Order not found", status=404)
    except Exception as e:
        return HttpResponse(f"Error generating QR code: {e}", status=500)


@login_required
def confirm_upi_payment(request, order_id):
    if request.method == 'POST':
        order = get_object_or_404(Order, id=order_id, user=request.user)

        order.payment_status = 'paid'
        order.save()

        # Create a notification for the user
        user_notifications(request.user, f"Your order #{order.id} has been confirmed.")

        return redirect('payment_success', order_id=order_id)

    return redirect('upi_payment', order_id=order_id)  # Redirect back if not a POST request

@login_required
def payment_success(request, order_id):
    order = None
    if order_id:
        try:
            order = Order.objects.get(id=order_id, user=request.user)
        except Order.DoesNotExist:
            pass
    
    context = {'order': order}
    return render(request, 'payment_success.html', context)


@login_required
def payment_failure(request):
    # Handle any failure messages or logging here
    return render(request, 'payment_failure.html')

@login_required
def index(request):
    # Fetch the unread notifications count for the logged-in user
    unread_notifications_count = Notification.objects.filter(user=request.user, is_read=False).count()
    
    return render(request, 'index.html', {
        'unread_notifications_count': unread_notifications_count,
    })

from django.utils.timezone import now
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

def user_notifications(user, message):
    """Creates a notification for the user with the given message."""
    try:
        Notification.objects.create(
            user=user,
            message=message,
            is_read=False,
            created_at=now()
        )
    except Exception as e:
        print(f"Error creating notification: {e}")

        
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id)
    
    # Mark the notification as read (you may need to implement this logic)
    notification.is_read = True  # Assuming you have an is_read field in your Notification model
    notification.save()
    
    return redirect('user_notifications')  # Redirect back to notifications page or wherever you want
def get_user_notifications(request):
    """Fetches notifications for the logged-in user."""
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, "notifications.html", {"notifications": notifications})

@login_required
def profile_view(request):
    user = request.user
    profile, created = Profile.objects.get_or_create(user=user)

    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        user.full_name = full_name if full_name else user.username

        # Handle date of birth parsing to ensure correct format
        dob_str = request.POST.get('dob')
        if dob_str:
            try:
                user.dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
            except ValueError:
                return render(request, 'profile.html', {
                    'error': 'Invalid date format. Please use YYYY-MM-DD.',
                    'full_name': user.full_name,
                    'dob': dob_str,
                    'semester': request.POST.get('semester'),
                    'year': request.POST.get('year'),
                    'branch': request.POST.get('branch'),
                    'email': request.POST.get('email'),
                    'bio': request.POST.get('bio'),
                    'profile_picture': profile.profile_picture.url if profile.profile_picture else None,
                })

        user.semester = request.POST.get('semester')
        user.year = request.POST.get('year')
        user.branch = request.POST.get('branch')
        user.email = request.POST.get('email')
        user.save()

        # Update profile-specific information
        profile.bio = request.POST.get('bio')
        profile_picture = request.FILES.get('profile_picture')
        if profile_picture:
            profile.profile_picture = profile_picture
        profile.save()

        return redirect('profile')

    context = {
        'full_name': user.full_name if user.full_name else user.username,
        'dob': user.dob.strftime('%Y-%m-%d') if user.dob else '',
        'semester': user.semester,
        'year': user.year,
        'branch': user.branch,
        'email': user.email,
        'bio': profile.bio,
        'profile_picture': profile.profile_picture.url if profile.profile_picture else None,
    }

    return render(request, 'profile.html', context)
