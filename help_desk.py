from tkinter import *
from tkinter import ttk
import webbrowser

from PIL import Image, ImageTk

import config
from config import asset
from ui_common import add_home_button

FONT = "times new roman"

GUIDE = [
    ("How to use the system", [
        "1.  Student Details - fill in the form (Student ID must be a number) and click Save.",
        "2.  Take Photo Sample - stand alone in front of the camera and slowly turn your head; 60 photos are taken and uploaded online.",
        "3.  Train Data - click TRAIN DATA after adding or changing any student's photos.",
        "4.  Face Detector - click Detect Your Face. Everyone in front of the camera is recognised at the same time and marked present.",
        "5.  Attendance - see who is present or absent on any date, mark attendance by hand, or export to CSV.",
    ]),
    ("What the colours mean in Face Detector", [
        "Green box   - student recognised, shown with name, roll, ID and department.",
        "Orange box  - 'Checking...' or 'Not sure': the face looks like more than one student. Look straight at the camera.",
        "Red box     - unknown face: this person has no photos in the system.",
    ]),
    ("Closing camera windows", [
        "Click the X on the camera window, or press Esc, Enter or Q.",
        "Every page has a Home button at the top right (or press Esc) to go back to the home page.",
    ]),
    ("Troubleshooting", [
        "Camera does not open - close other apps using the camera (Zoom, Teams, browser) and try again.",
        "Student not recognised - retake their photos in good light, then click Train Data again.",
        "Two similar-looking students get 'Not sure' - retake both students' photos, facing the camera, then Train Data.",
        "'Could not load data' - check the internet connection; all data is stored online.",
        "Forgot or want to change the admin password - run:  py -3.12 change_password.py",
    ]),
]


class Help:
    def __init__(self, root):
        self.root = root
        self.root.geometry("1530x790+0+0")
        self.root.title("Face Recognition System - Help Desk")

        img = Image.open(asset("college_images", "wp2551980.jpg")).resize((1530, 790), Image.Resampling.LANCZOS)
        self.photo_bg = ImageTk.PhotoImage(img)
        bg = Label(self.root, image=self.photo_bg)
        bg.place(x=0, y=0, width=1530, height=790)

        Label(bg, text="HELP DESK", font=(FONT, 35, "bold"), bg="white", fg="blue").place(
            x=0, y=0, width=1530, height=45)

        # Left: picture and contact card
        left = Frame(bg, bd=2, relief=RIDGE, bg="white")
        left.place(x=20, y=65, width=430, height=690)
        img_l = Image.open(asset("college_images", "help.jpg")).resize((420, 300), Image.Resampling.LANCZOS)
        self.photo_left = ImageTk.PhotoImage(img_l)
        Label(left, image=self.photo_left, bg="white").pack(pady=5)

        Label(left, text="Need help?", font=(FONT, 22, "bold"), bg="white", fg="darkblue").pack(pady=(15, 5))
        Label(left, text="Contact the support team", font=(FONT, 14), bg="white").pack()
        Label(left, text=f"Email:  {config.HELP_EMAIL}", font=(FONT, 14, "bold"), bg="white").pack(pady=(18, 4))
        Label(left, text=f"Phone:  {config.HELP_PHONE}", font=(FONT, 14, "bold"), bg="white").pack(pady=4)
        Button(left, text="Email Support", command=self.email_support, cursor="hand2", width=20,
               font=(FONT, 14, "bold"), bg="darkblue", fg="white").pack(pady=18)
        Button(left, text="Open Online Database", command=lambda: webbrowser.open(config.DASHBOARD_URL),
               cursor="hand2", width=20, font=(FONT, 14, "bold"), bg="#1f6f43", fg="white").pack()

        # Right: user guide
        right = LabelFrame(bg, bd=2, relief=RIDGE, text="User Guide", font=(FONT, 15, "bold"), bg="white")
        right.place(x=470, y=65, width=1040, height=690)
        text = Text(right, wrap=WORD, font=(FONT, 14), bg="white", bd=0, padx=18, pady=10,
                    spacing1=3, spacing3=3)
        sy = ttk.Scrollbar(right, orient=VERTICAL, command=text.yview)
        text.configure(yscrollcommand=sy.set)
        sy.pack(side=RIGHT, fill=Y)
        text.pack(fill=BOTH, expand=1)
        text.tag_configure("h", font=(FONT, 18, "bold"), foreground="darkblue", spacing1=14, spacing3=6)
        for heading, lines in GUIDE:
            text.insert(END, heading + "\n", "h")
            for line in lines:
                text.insert(END, line + "\n")
        text.configure(state=DISABLED)

        add_home_button(self.root)

    def email_support(self):
        webbrowser.open(f"mailto:{config.HELP_EMAIL}?subject=Face%20Recognition%20System%20Help")


if __name__ == "__main__":
    root = Tk()
    obj = Help(root)
    root.mainloop()
