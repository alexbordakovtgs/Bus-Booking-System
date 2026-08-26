import tkinter as tk

# settings
# a bunk is $50 and a seat is $25
BUNK_PRICE = 50.00
SEAT_PRICE = 25.00
MAX_BUNKS = 15
MAX_SEATS = 20
GST_RATE = 1.15          # divide by this to get the price without GST

GREY = "#777777"
RED = "#B00020"
GREEN = "#1E7A34"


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

    def __init__(self, name, service, bunks, seats):
        self.name = name
        self.service = service
        self.bunks = bunks
        self.seats = seats

    def bunk_total(self):
        return self.bunks * BUNK_PRICE

    def seat_total(self):
        return self.seats * SEAT_PRICE

    def total(self):
        return self.bunk_total() + self.seat_total()

    # GST is already inside the ticket price, so we take it back out
    def gst(self):
        return self.total() - self.total() / GST_RATE


SERVICES = {
    "PN to AKL": Service("PN to AKL", "Palmerston North -> Auckland", MAX_BUNKS, MAX_SEATS),
    "AKL to PN": Service("AKL to PN", "Auckland -> Palmerston North", MAX_BUNKS, MAX_SEATS),
}

current_booking = None


# checking

def find_errors(name, bunk_text, seat_text):
    errors = []

    if name.strip() == "":
        errors.append("Name: can't be empty")

    if not bunk_text.isdigit() or int(bunk_text) > MAX_BUNKS:
        errors.append("Bunks: whole number, 0 to " + str(MAX_BUNKS))

    if not seat_text.isdigit() or int(seat_text) > MAX_SEATS:
        errors.append("Seats: whole number, 0 to " + str(MAX_SEATS))

    return errors


def find_full_errors(service, bunks, seats):
    errors = []
    if bunks > service.bunks_left():
        errors.append(f"Only {service.bunks_left()} bunks left")
    if seats > service.seats_left():
        errors.append(f"Only {service.seats_left()} seats left")
    return errors


# swapping screens

# only one Frame is shown at a time, so the booking stays in one Tk window
def show_step1():
    step2.pack_forget()
    step1.pack(fill="both", expand=True)


def show_step2():
    step1.pack_forget()
    step2.pack(fill="both", expand=True)


def update_left_label():
    service = SERVICES[direction_var.get()]
    left_label.config(text=f"Left tonight: {service.bunks_left()} bunks, "
                           f"{service.seats_left()} seats")


# throws away everything inside a frame so it can be built again from nothing
# frame contents change with the booking, so the labels are rebuilt from the current data
def empty_box(box):
    for widget in box.winfo_children():
        widget.destroy()


# buttons

def clear_form():
    name_entry.delete(0, tk.END)
    bunk_entry.delete(0, tk.END)
    seat_entry.delete(0, tk.END)
    direction_var.set(first_code)
    step1_message.config(text="")
    update_left_label()


def go_next():
    global current_booking

    name = name_entry.get()
    service = SERVICES[direction_var.get()]
    bunk_text = bunk_entry.get()
    seat_text = seat_entry.get()

    errors = find_errors(name, bunk_text, seat_text)
    if errors:
        step1_message.config(text="\n".join(errors))
        return

    bunks = int(bunk_text)
    seats = int(seat_text)

    errors = find_full_errors(service, bunks, seats)
    if errors:
        step1_message.config(text="\n".join(errors))
        return

    current_booking = Booking(name, service, bunks, seats)
    step1_message.config(text="")
    fill_step2(current_booking)
    show_step2()


# rebuilds the three boxes on screen 2 from the booking it is given
def fill_step2(booking):
    step2_message.config(text="", fg=RED)

    empty_box(passenger_box)
    tk.Label(passenger_box, text="Name", bg="white", fg=GREY,
             font=("Arial", 8)).grid(row=0, column=0, sticky="w")
    tk.Label(passenger_box, text=booking.name, bg="#EFEFEF",
             padx=6, pady=3).grid(row=1, column=0, sticky="w")

    empty_box(service_box)
    tk.Label(service_box, text=booking.service.label, bg="white",
             font=("Arial", 9, "bold")).grid(row=0, column=0, columnspan=2,
                                             sticky="w", pady=(0, 6))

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
    tk.Label(cost_box, text="Total (GST inclusive)", bg="white",
             font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
    tk.Label(cost_box, text=f"${booking.total():.2f}", bg="white",
             font=("Arial", 10, "bold")).grid(row=0, column=1, sticky="e")
    tk.Label(cost_box, text="GST portion (included in total)", bg="white",
             fg=GREY).grid(row=1, column=0, sticky="w")
    tk.Label(cost_box, text=f"${booking.gst():.2f}", bg="white",
             fg=GREY).grid(row=1, column=1, sticky="e")
    cost_box.grid_columnconfigure(1, minsize=100)


def go_back():
    name_entry.delete(0, tk.END)
    name_entry.insert(0, current_booking.name)
    direction_var.set(current_booking.service.code)
    bunk_entry.delete(0, tk.END)
    bunk_entry.insert(0, str(current_booking.bunks))
    seat_entry.delete(0, tk.END)
    seat_entry.insert(0, str(current_booking.seats))
    update_left_label()
    show_step1()


# the only place seats actually get sold
def confirm_booking():
    booking = current_booking
    booking.service.sell(booking.bunks, booking.seats)
    step2_message.config(text="Booking confirmed", fg=GREEN)
    update_left_label()


# window

window = tk.Tk()
window.title("Massey Coachlines - Bus Booking System")
window.geometry("400x520")

step1 = tk.Frame(window, bg="white")
step2 = tk.Frame(window, bg="white")

# screen 1

tk.Label(step1, text="New booking", bg="white", font=("Arial", 12, "bold")).pack(pady=8)

tk.Label(step1, text="Name", bg="white").pack()
name_entry = tk.Entry(step1, width=35)
name_entry.pack()

tk.Label(step1, text="Direction", bg="white").pack(pady=(8, 0))

# one radio button per service, so a third route needs no new widget code
first_code = list(SERVICES)[0]
direction_var = tk.StringVar(value=first_code)
for service in SERVICES.values():
    tk.Radiobutton(step1, text=service.label, bg="white", variable=direction_var,
                   value=service.code, command=update_left_label
                   ).pack(anchor="w", padx=40)

tk.Label(step1, text="Bunks", bg="white").pack(pady=(8, 0))
bunk_entry = tk.Entry(step1, width=6)
bunk_entry.pack()

tk.Label(step1, text="Seats", bg="white").pack()
seat_entry = tk.Entry(step1, width=6)
seat_entry.pack()

step1_message = tk.Label(step1, text="", fg=RED, bg="white", justify="left")
step1_message.pack(pady=8)

buttons1 = tk.Frame(step1, bg="white")
buttons1.pack()
tk.Button(buttons1, text="Clear", command=clear_form, width=10).pack(side="left", padx=4)
tk.Button(buttons1, text="Next >", command=go_next, width=10).pack(side="left", padx=4)

left_label = tk.Label(step1, text="", bg="#EFEFEF", width=45)
left_label.pack(pady=10)

# screen 2

tk.Label(step2, text="Check your booking", bg="white",
         font=("Arial", 12, "bold")).pack(pady=8)

passenger_box = tk.LabelFrame(step2, text="PASSENGER", bg="white", padx=8, pady=8)
passenger_box.pack(fill="x", padx=20, pady=4)

service_box = tk.LabelFrame(step2, text="SERVICE", bg="white", padx=8, pady=8)
service_box.pack(fill="x", padx=20, pady=4)

cost_box = tk.LabelFrame(step2, text="COST", bg="white", padx=8, pady=8)
cost_box.pack(fill="x", padx=20, pady=4)

step2_message = tk.Label(step2, text="", bg="white")
step2_message.pack(pady=8)

buttons2 = tk.Frame(step2, bg="white")
buttons2.pack()
tk.Button(buttons2, text="< Edit", command=go_back, width=10).pack(side="left", padx=4)
tk.Button(buttons2, text="Confirm booking", command=confirm_booking).pack(side="left", padx=4)

update_left_label()
show_step1()
window.mainloop()
