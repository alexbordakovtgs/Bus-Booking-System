import tkinter as tk
from tkinter import messagebox
import re

MAX_BUNKS = 15
MAX_SEATS = 20
# a bunk is $50 and a seat is $25
BUNK_PRICE = 50.00
SEAT_PRICE = 25.00
GST_RATE = 1.15          # divide by this to get the price without GST
LOG_FILE = "bookings_log.txt"

BLUE = "#003C71"
GOLD = "#FFB81C"
GREY = "#777777"
RED = "#B00020"
RED_BG = "#FFF3F3"
GREEN = "#1E7A34"
GREEN_BG = "#F1FBF3"


class Service:
    # each direction has its own stock, so one route cannot use the other route's seats
    # one night's bus, keeps track of what has already been sold

    def __init__(self, code, label, bunks, seats):
        self.code = code
        self.label = label
        self.bunks = bunks
        self.seats = seats
        self.bunks_sold = 0
        self.seats_sold = 0

    # worked out from what has been sold, never stored on its own
    def bunks_left(self):
        return self.bunks - self.bunks_sold

    def seats_left(self):
        return self.seats - self.seats_sold

    # called from confirm_booking once the user says yes
    def sell(self, bunks, seats):
        self.bunks_sold += bunks
        self.seats_sold += seats


class Booking:
    # one customer's order, holds no widgets so it can be tested on its own

    def __init__(self, name, phone, service, bunks, seats):
        self.name = name
        self.phone = phone
        self.service = service
        self.bunks = bunks
        self.seats = seats
        self.reference = ""
        self.confirmed = False

    def bunk_total(self):
        return self.bunks * BUNK_PRICE

    def seat_total(self):
        return self.seats * SEAT_PRICE

    def total(self):
        return self.bunk_total() + self.seat_total()

    # GST is already inside the ticket price, so we take it back out
    def gst(self):
        return self.total() - self.total() / GST_RATE


# add a route here and the radio buttons, the counter and the checks all follow
SERVICES = {
    "PN to AKL": Service("PN to AKL", "Palmerston North -> Auckland", MAX_BUNKS, MAX_SEATS),
    "AKL to PN": Service("AKL to PN", "Auckland -> Palmerston North", MAX_BUNKS, MAX_SEATS),
}

# confirmed bookings stay in a list while the program is running
bookings = []
current_booking = None
next_reference_number = None  # set further down, once load_next_reference() exists


# shared widget builders keep repeated interface code in one place
def make_header(parent, step_text):
    bar = tk.Frame(parent, bg=BLUE)
    bar.pack(fill="x")
    tk.Label(bar, text="Massey Coachlines", bg=BLUE, fg="white",
             font=("Arial", 11, "bold"), padx=12, pady=8).pack(side="left")
    tk.Label(bar, text=step_text, bg=BLUE, fg="white",
             font=("Arial", 10), padx=12, pady=8).pack(side="right")


def make_message_box(parent):
    # always on screen, empty when there is nothing to say
    return tk.Label(parent, text="", fg=RED, bg=RED_BG, bd=1, relief="solid",
                    justify="left", anchor="nw", wraplength=380,
                    padx=8, pady=8, height=3)


# bunks and seats use the same stepper with different limits
def make_stepper(parent, row, column, title, hint, limit, padx=0):
    # number box with - and + buttons, returns the Entry so we can read it later
    tk.Label(parent, text=title, bg="white", font=("Arial", 9, "bold")
             ).grid(row=row, column=column, sticky="w", pady=(8, 0), padx=padx)

    frame = tk.Frame(parent, bg="white")
    frame.grid(row=row + 1, column=column, sticky="w", padx=padx)

    entry = tk.Entry(frame, width=6, justify="center")
    entry.insert(0, "0")

    # the buttons keep the value inside the same limits used by validation
    def change(step):
        try:
            number = int(entry.get()) + step
        except ValueError:
            number = 0
        number = max(0, min(limit, number))
        entry.delete(0, tk.END)
        entry.insert(0, str(number))

    tk.Button(frame, text="-", width=2, command=lambda: change(-1)).pack(side="left")
    entry.pack(side="left", padx=4)
    tk.Button(frame, text="+", width=2, command=lambda: change(1)).pack(side="left")

    tk.Label(parent, text=hint, bg="white", fg=GREY, font=("Arial", 8)
             ).grid(row=row + 2, column=column, sticky="w", pady=(0, 6), padx=padx)
    return entry


# one character check is enough to reject a name containing a digit
# checking
def name_has_digits(name):
    for letter in name:
        if letter.isdigit():
            return True
    return False


# checks what was typed, returns a list of problems, empty list means all good
def find_errors(name, phone, bunk_text, seat_text):
    errors = []

    if name.strip() == "" or name_has_digits(name):
        errors.append("Name: text, can't be empty")

    if phone.strip() == "" or not phone.isdigit():
        errors.append("Mobile phone: digits only, can't be empty")

    if not bunk_text.isdigit() or int(bunk_text) > MAX_BUNKS:
        errors.append(f"Bunks: whole number, 0 to {MAX_BUNKS}")

    if not seat_text.isdigit() or int(seat_text) > MAX_SEATS:
        errors.append(f"Seats: whole number, 0 to {MAX_SEATS}")

    # only worth checking once both boxes hold real numbers
    if bunk_text.isdigit() and seat_text.isdigit():
        if int(bunk_text) == 0 and int(seat_text) == 0:
            errors.append("Pick at least one bunk or seat")

    return errors


# second round of checks, this time against what is still free on that bus
def find_full_errors(service, bunks, seats):
    errors = []
    if bunks > service.bunks_left():
        errors.append(f"Only {service.bunks_left()} bunks left. Pick fewer, or take seats instead.")
    if seats > service.seats_left():
        errors.append(f"Only {service.seats_left()} seats left. Pick fewer, or take bunks instead.")
    return errors


# zfill keeps every reference the same width
def make_reference(reference_number):
    return "BK" + str(reference_number).zfill(4)


# starts after the highest reference already stored in the log
def load_next_reference():
    highest = 0

    try:
        with open(LOG_FILE, "r") as file:
            for line in file:
                match = re.match(r"BK(\d+)", line.strip())
                if match:
                    highest = max(highest, int(match.group(1)))
    except OSError:
        pass

    return highest + 1


# only one Frame is shown at a time, so the booking stays in one Tk window
def show_step1():
    step2.pack_forget()
    step1.pack(fill="both", expand=True)


def show_step2():
    step1.pack_forget()
    step2.pack(fill="both", expand=True)


# called by the two radio buttons and after every screen change
def update_left_label():
    service = SERVICES[direction_var.get()]
    left_label.config(text=f"Left tonight: {service.bunks_left()} bunks, {service.seats_left()} seats")


# called by the Clear button, puts screen 1 back to how it started
def clear_form():
    name_entry.delete(0, tk.END)
    phone_entry.delete(0, tk.END)
    direction_var.set(first_code)
    bunk_entry.delete(0, tk.END)
    bunk_entry.insert(0, "0")
    seat_entry.delete(0, tk.END)
    seat_entry.insert(0, "0")
    step1_message.config(text="")
    update_left_label()


# called by the Next button, builds a Booking only if every check passes
def go_next():
    global current_booking

    name = name_entry.get()
    phone = phone_entry.get()
    service = SERVICES[direction_var.get()]
    bunk_text = bunk_entry.get()
    seat_text = seat_entry.get()

    errors = find_errors(name, phone, bunk_text, seat_text)
    if errors:
        step1_message.config(text="\n".join(errors))
        return

    bunks = int(bunk_text)
    seats = int(seat_text)

    errors = find_full_errors(service, bunks, seats)
    if errors:
        step1_message.config(text="\n".join(errors))
        return

    current_booking = Booking(name, phone, service, bunks, seats)
    step1_message.config(text="")
    fill_step2(current_booking)
    show_step2()


# frame contents change with the booking, so the labels are rebuilt from the current data
def empty_box(box):
    for widget in box.winfo_children():
        widget.destroy()


# rebuilds the three boxes on screen 2 from the booking it is given
def fill_step2(booking):
    step2_message.config(text="", fg=RED, bg=RED_BG)
    confirm_button.config(state="normal")

    empty_box(passenger_box)
    tk.Label(passenger_box, text="Name", bg="white", fg=GREY, font=("Arial", 8)
             ).grid(row=0, column=0, sticky="w")
    tk.Label(passenger_box, text="Mobile phone", bg="white", fg=GREY, font=("Arial", 8)
             ).grid(row=0, column=1, sticky="w", padx=(20, 0))
    tk.Label(passenger_box, text=booking.name, bg="#EFEFEF", padx=6, pady=3
             ).grid(row=1, column=0, sticky="w")
    tk.Label(passenger_box, text=booking.phone, bg="#EFEFEF", padx=6, pady=3
             ).grid(row=1, column=1, sticky="w", padx=(20, 0))

    empty_box(service_box)
    tk.Label(service_box, text=booking.service.label, bg="white", font=("Arial", 9, "bold")
             ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

    # a line only appears if that kind of ticket was actually ordered
    lines = []
    if booking.bunks > 0:
        lines.append((f"{booking.bunks} x Bunk @ ${BUNK_PRICE:.2f}", booking.bunk_total()))
    if booking.seats > 0:
        lines.append((f"{booking.seats} x Seat @ ${SEAT_PRICE:.2f}", booking.seat_total()))

    for row, line in enumerate(lines, start=1):
        text, amount = line
        tk.Label(service_box, text=text, bg="white").grid(row=row, column=0, sticky="w")
        tk.Label(service_box, text=f"${amount:.2f}", bg="white").grid(row=row, column=1, sticky="e")
    service_box.grid_columnconfigure(1, minsize=100)

    empty_box(cost_box)
    tk.Label(cost_box, text="Total (GST inclusive)", bg="white", font=("Arial", 10, "bold")
             ).grid(row=0, column=0, sticky="w")
    tk.Label(cost_box, text=f"${booking.total():.2f}", bg="white", font=("Arial", 10, "bold")
             ).grid(row=0, column=1, sticky="e")
    tk.Label(cost_box, text="GST portion (included in total)", bg="white", fg=GREY
             ).grid(row=1, column=0, sticky="w")
    tk.Label(cost_box, text=f"${booking.gst():.2f}", bg="white", fg=GREY
             ).grid(row=1, column=1, sticky="e")
    cost_box.grid_columnconfigure(1, minsize=100)


# called by the Edit button, puts the booking back into the boxes on screen 1
def go_back():
    name_entry.delete(0, tk.END)
    name_entry.insert(0, current_booking.name)
    phone_entry.delete(0, tk.END)
    phone_entry.insert(0, current_booking.phone)
    direction_var.set(current_booking.service.code)
    bunk_entry.delete(0, tk.END)
    bunk_entry.insert(0, str(current_booking.bunks))
    seat_entry.delete(0, tk.END)
    seat_entry.insert(0, str(current_booking.seats))
    update_left_label()
    show_step1()


# writes one line per booking, the program keeps going if the file is locked
# append keeps earlier bookings instead of replacing the file
def save_to_file(booking):
    try:
        with open(LOG_FILE, "a") as file:
            file.write(f"{booking.reference}, {booking.name}, {booking.phone}, "
                       f"{booking.service.code}, bunks={booking.bunks}, "
                       f"seats={booking.seats}, cost=${booking.total():.2f}\n")
        return True
    except OSError:
        return False


# called by the Confirm button, this is the only place seats actually get sold
def confirm_booking():
    global current_booking, next_reference_number

    booking = current_booking
    if booking is None or booking.confirmed:
        return

    # set this first so a second click cannot sell the same booking again
    booking.confirmed = True
    confirm_button.config(state="disabled")

    booking.service.sell(booking.bunks, booking.seats)
    booking.reference = make_reference(next_reference_number)
    next_reference_number += 1
    bookings.append(booking)

    if save_to_file(booking):
        step2_message.config(text=f"Booking reference: {booking.reference}",
                             fg=GREEN, bg=GREEN_BG)
    else:
        step2_message.config(text=f"Booking reference: {booking.reference}\n"
                                  f"Warning: could not write to {LOG_FILE}",
                             fg=RED, bg=RED_BG)

    messagebox.showinfo("Booking confirmed", f"Your booking reference is {booking.reference}")

    # a confirmed booking finishes the flow and starts a fresh booking
    current_booking = None
    clear_form()
    show_step1()

# load_next_reference() is defined above by this point, so it's safe to call here.
# This used to be called at the top of the file, before the function existed,
# which crashed the program on startup with a NameError - moved down to fix that.
next_reference_number = load_next_reference()

window = tk.Tk()
window.title("Massey Coachlines - Bus Booking System")
window.geometry("440x640")
window.resizable(False, False)

step1 = tk.Frame(window, bg="white")
step2 = tk.Frame(window, bg="white")


make_header(step1, "Step 1 of 2")

body1 = tk.Frame(step1, bg="white", padx=20, pady=15)
body1.pack(fill="both", expand=True)

tk.Label(body1, text="New booking", bg="white", font=("Arial", 13, "bold")
         ).grid(row=0, column=0, columnspan=2, sticky="w")
tk.Label(body1, text="Fields with * have to be filled in", bg="white", fg=GREY,
         font=("Arial", 8)).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 10))

tk.Label(body1, text="Name *", bg="white", font=("Arial", 9, "bold")
         ).grid(row=2, column=0, columnspan=2, sticky="w")
name_entry = tk.Entry(body1, width=45)
name_entry.grid(row=3, column=0, columnspan=2, sticky="we")
tk.Label(body1, text="text, can't be empty", bg="white", fg=GREY, font=("Arial", 8)
         ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(0, 6))

tk.Label(body1, text="Mobile phone *", bg="white", font=("Arial", 9, "bold")
         ).grid(row=5, column=0, columnspan=2, sticky="w")
phone_entry = tk.Entry(body1, width=45)
phone_entry.grid(row=6, column=0, columnspan=2, sticky="we")
tk.Label(body1, text="digits only, the leading 0 has to survive (stored as text)",
         bg="white", fg=GREY, font=("Arial", 8)
         ).grid(row=7, column=0, columnspan=2, sticky="w", pady=(0, 6))

tk.Label(body1, text="Direction *", bg="white", font=("Arial", 9, "bold")
         ).grid(row=8, column=0, columnspan=2, sticky="w")

# one radio button per service, so a third route needs no new widget code
first_code = list(SERVICES)[0]
direction_var = tk.StringVar(value=first_code)
for offset, service in enumerate(SERVICES.values()):
    tk.Radiobutton(body1, text=service.label, bg="white", variable=direction_var,
                   value=service.code, command=update_left_label
                   ).grid(row=9 + offset, column=0, columnspan=2, sticky="w")

hint_row = 9 + len(SERVICES)
tk.Label(body1, text="one of two, stored as text", bg="white", fg=GREY, font=("Arial", 8)
         ).grid(row=hint_row, column=0, columnspan=2, sticky="w", pady=(0, 6))

bunk_entry = make_stepper(body1, hint_row + 1, 0, "Bunks *",
                          f"whole number, 0 to {MAX_BUNKS}", MAX_BUNKS)
seat_entry = make_stepper(body1, hint_row + 1, 1, "Seats *",
                          f"whole number, 0 to {MAX_SEATS}", MAX_SEATS, padx=(20, 0))
body1.grid_columnconfigure(1, minsize=160)

step1_message = make_message_box(body1)
step1_message.grid(row=hint_row + 4, column=0, columnspan=2, sticky="we", pady=(6, 4))

buttons1 = tk.Frame(body1, bg="white")
buttons1.grid(row=hint_row + 5, column=0, columnspan=2, sticky="we", pady=(6, 6))
tk.Button(buttons1, text="Clear", command=clear_form, width=10).pack(side="left")
tk.Button(buttons1, text="Next >", bg=GOLD, font=("Arial", 10, "bold"),
          command=go_next, width=10).pack(side="right")

left_label = tk.Label(body1, text="", bg="#EFEFEF", anchor="w", padx=8, pady=4)
left_label.grid(row=hint_row + 6, column=0, columnspan=2, sticky="we", pady=(4, 0))


make_header(step2, "Step 2 of 2")

body2 = tk.Frame(step2, bg="white", padx=20, pady=15)
body2.pack(fill="both", expand=True)

tk.Label(body2, text="Check your booking", bg="white", font=("Arial", 13, "bold")
         ).pack(anchor="w")
tk.Label(body2, text="Nothing is saved until you press Confirm booking", bg="white",
         fg=GREY, font=("Arial", 8)).pack(anchor="w", pady=(0, 10))

passenger_box = tk.LabelFrame(body2, text="PASSENGER", bg="white", padx=8, pady=8)
passenger_box.pack(fill="x", pady=4)

service_box = tk.LabelFrame(body2, text="SERVICE", bg="white", padx=8, pady=8)
service_box.pack(fill="x", pady=4)

cost_box = tk.LabelFrame(body2, text="COST", bg="white", padx=8, pady=8)
cost_box.pack(fill="x", pady=4)

step2_message = make_message_box(body2)
step2_message.pack(fill="x", pady=(6, 4))

buttons2 = tk.Frame(body2, bg="white")
buttons2.pack(fill="x", pady=(6, 0))
tk.Button(buttons2, text="< Edit", command=go_back, width=10).pack(side="left")
confirm_button = tk.Button(buttons2, text="Confirm booking", bg=GOLD,
                             font=("Arial", 10, "bold"), command=confirm_booking)
confirm_button.pack(side="right")


update_left_label()
show_step1()
window.mainloop()