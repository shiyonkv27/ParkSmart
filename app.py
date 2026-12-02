
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user,
    login_required, logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from pathlib import Path
import os

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "dev-key-change-before-deployment"
)
app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + str(Path(app.instance_path) / "parking.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

Path(app.instance_path).mkdir(parents=True, exist_ok=True)

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# DATABASE MODELS

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class ParkingSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slot_number = db.Column(db.String(20), unique=True, nullable=False)
    location = db.Column(db.String(100), default="Ground Floor")


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey("parking_slot.id"), nullable=False)
    status = db.Column(db.String(20), default="active")

    slot = db.relationship("ParkingSlot")
    user = db.relationship("User")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# HOME PAGE

@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    
    return render_template("index.html")


# REGISTER

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or len(password) < 8:
            flash("Enter all details. Password must be at least 8 characters.")
            return redirect(url_for("register"))

        existing = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()

        if existing:
            flash("Username or email already exists.")
            return redirect(url_for("register"))

        user = User(
            username=username,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(user)
        db.session.commit()

        flash("Account created! Please log in.")
        return redirect(url_for("login"))

    return render_template("register.html")


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# LOGOUT

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


# DASHBOARD

@app.route("/dashboard")
@login_required
def dashboard():
    slots = ParkingSlot.query.order_by(ParkingSlot.id).all()

    active_bookings = Booking.query.filter_by(status="active").all()
    booked_slot_ids = {booking.slot_id for booking in active_bookings}

    my_bookings = Booking.query.filter_by(
        user_id=current_user.id,
        status="active"
    ).all()

    available_count = len(slots) - len(booked_slot_ids)

    return render_template(
        "dashboard.html",
        slots=slots,
        booked_slot_ids=booked_slot_ids,
        my_bookings=my_bookings,
        available_count=available_count,
        occupied_count=len(booked_slot_ids)
    )


# BOOK A PARKING SLOT


# BOOK A PARKING SLOT

@app.route("/book/<int:slot_id>", methods=["POST"])
@login_required
def book_slot(slot_id):
    slot = db.session.get(ParkingSlot, slot_id)

    if not slot:
        flash("Parking slot not found.")
        return redirect(url_for("dashboard"))

    existing = Booking.query.filter_by(
        slot_id=slot_id,
        status="active"
    ).first()

    if existing:
        flash("Sorry! This parking slot is already booked.")
    else:
        booking = Booking(
            user_id=current_user.id,
            slot_id=slot_id
        )

        db.session.add(booking)
        db.session.commit()

        flash("Successfully booked {}!".format(slot.slot_number))

    return redirect(url_for("dashboard"))



# CANCEL BOOKING

@app.route("/cancel/<int:booking_id>", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    booking = db.session.get(Booking, booking_id)

    if not booking or booking.user_id != current_user.id:
        flash("Booking not found.")
    elif booking.status != "active":
        flash("This booking is already cancelled.")
    else:
        booking.status = "cancelled"
        db.session.commit()
        flash("Your booking has been cancelled.")

    return redirect(url_for("dashboard"))


# INITIALIZE DATABASE

def initialize_database():
    with app.app_context():
        db.create_all()

        if ParkingSlot.query.count() == 0:
            for floor, prefix in [
                ("Ground Floor", "G"),
                ("First Floor", "F")
            ]:
                for number in range(1, 7):
                    db.session.add(
                        ParkingSlot(
                            slot_number=f"{prefix}{number:02d}",
                            location=floor
                        )
                    )

            db.session.commit()


if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)
