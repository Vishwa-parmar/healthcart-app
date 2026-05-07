from flask_mail import Message

# Reusable email sending function
def send_email(mail, to, subject, body):
    try:
        msg = Message(subject, recipients=[to])
        msg.body = body.strip()
        mail.send(msg)
        print(f"✅ Email sent to {to}")
        return True
    except Exception as e:
        print(f"❌ Error sending email to {to}: {e}")
        return False


# 1. Welcome Email after Registration
def send_welcome_email(mail, user_email, user_name):
    subject = "Welcome to HealthCart – Your Trusted Health Partner"
    body = f"""
Hi {user_name},

Welcome to HealthCart! 🎉

We’re excited to have you onboard. With your new account, you can:
• Order medicines from the comfort of your home
• Book appointments with trusted doctors
• Track your prescriptions and deliveries easily

Our goal is to make healthcare simple, fast, and reliable for you.

If you ever need help, just reply to this email – our support team is always ready.

Stay healthy,  
The HealthCart Team
    """
    return send_email(mail, user_email, subject, body)


# 2. Order Confirmation
def send_order_confirmation(mail, user_email, user_name, order_id):
    
    subject = f"Order Confirmation – #{order_id}"
    body = f"""
Hi {user_name},

Your order has been successfully placed! 🛒

Order ID: {order_id}

We’ll notify you once your order is out for delivery.  
Thank you for choosing HealthCart for your healthcare needs.

Stay safe and healthy,  
The HealthCart Team
    """
    return send_email(mail, user_email, subject, body)


# 3. Order Delivered
def send_delivery_confirmation(mail, user_email, user_name, order_id):
    subject = f"Your Order #{order_id} Has Been Delivered"
    body = f"""
Hi {user_name},

Good news – your order #{order_id} has been successfully delivered! 📦

We hope the products reach you in perfect condition and serve your needs well.  
If you have any concerns or feedback, please let us know – your opinion matters to us.

Thank you for trusting HealthCart. We look forward to serving you again!

Best wishes,  
The HealthCart Team
    """
    return send_email(mail, user_email, subject, body)


# 4. Appointment Booking Confirmation
def send_appointment_confirmation(mail, user_email, user_name, doctor_name, date, time):
    subject = f"Appointment Confirmation with Dr. {doctor_name}"
    body = f"""
Hi {user_name},

Your appointment has been successfully booked. 🩺

Doctor: Dr. {doctor_name}  
Date: {date}  
Time: {time}

Please ensure you are available on time and carry any relevant medical reports.  
We’ll send you a reminder a day before your appointment.

Wishing you good health,  
The HealthCart Team
    """
    return send_email(mail, user_email, subject, body)


# 5. Appointment Cancellation Notice
def send_appointment_cancellation(mail, user_email, user_name, doctor_name, date, time, reason=None):
    subject = f"Appointment Cancelled with Dr. {doctor_name}"
    body = f"""
Hi {user_name},

We’re sorry to inform you that your appointment has been cancelled. ❌

Doctor: Dr. {doctor_name}  
Date: {date}  
Time: {time}

"""
    if reason:
        body += f"Reason: {reason}\n\n"

    body += """
You may reschedule your appointment at any time through HealthCart.

We apologise for any inconvenience caused and appreciate your understanding.

Warm regards,  
The HealthCart Team
    """
    return send_email(mail, user_email, subject, body)
