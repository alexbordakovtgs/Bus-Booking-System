import tkinter as tk

# settings
# a bunk is $50 and a seat is $25
BUNK_PRICE = 50.00
SEAT_PRICE = 25.00
MAX_BUNKS = 15
MAX_SEATS = 20

DIRECTIONS = ["Palmerston North -> Auckland", "Auckland -> Palmerston North"]


# checking

# hands back a list of what is wrong. An empty list means the form is fine.
# A list rather than one message, because a person can get two things wrong
# at once and should be told about both.
def find_errors(name, bunk_text, seat_text):
    errors = []

    if name.strip() == "":
        errors.append("Name: can't be empty")

    # isdigit() is doing double duty - it rejects letters and empty text
    if not bunk_text.isdigit() or int(bunk_text) > MAX_BUNKS:
        errors.append("Bunks: whole number, 0 to " + str(MAX_BUNKS))

    if not seat_text.isdigit() or int(seat_text) > MAX_SEATS:
        errors.append("Seats: whole number, 0 to " + str(MAX_SEATS))

    return errors


# buttons

# this runs when the button gets clicked
def book():
    name = name_entry.get()
    bunk_text = bunk_entry.get()
    seat_text = seat_entry.get()

    errors = find_errors(name, bunk_text, seat_text)
    if errors:
        result_label.config(text="\n".join(errors), fg="red")
        return

    # safe to convert now, find_errors has already proved these are digits
    bunks = int(bunk_text)
    seats = int(seat_text)
    total = bunks * BUNK_PRICE + seats * SEAT_PRICE

    result_label.config(text=f"{name}\n{direction_var.get()}\nTotal ${total:.2f}",
                        fg="black")


def clear_form():
    name_entry.delete(0, tk.END)
    bunk_entry.delete(0, tk.END)
    seat_entry.delete(0, tk.END)
    direction_var.set(DIRECTIONS[0])
    result_label.config(text="")


# window

window = tk.Tk()
window.title("Massey Coachlines")
window.geometry("360x360")

tk.Label(window, text="New booking", font=("Arial", 12, "bold")).pack(pady=8)

tk.Label(window, text="Name").pack()
name_entry = tk.Entry(window, width=35)
name_entry.pack()

tk.Label(window, text="Direction").pack(pady=(8, 0))
direction_var = tk.StringVar(value=DIRECTIONS[0])
for direction in DIRECTIONS:
    tk.Radiobutton(window, text=direction, variable=direction_var,
                   value=direction).pack(anchor="w", padx=40)

tk.Label(window, text="Bunks").pack(pady=(8, 0))
bunk_entry = tk.Entry(window, width=6)
bunk_entry.pack()

tk.Label(window, text="Seats").pack()
seat_entry = tk.Entry(window, width=6)
seat_entry.pack()

result_label = tk.Label(window, text="", justify="left")
result_label.pack(pady=10)

buttons = tk.Frame(window)
buttons.pack()
tk.Button(buttons, text="Clear", command=clear_form, width=10).pack(side="left", padx=4)
tk.Button(buttons, text="Book", command=book, width=10).pack(side="left", padx=4)

window.mainloop()
