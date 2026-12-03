from tkinter import *

from PIL import Image, ImageTk

import config
from config import asset
from ui_common import add_home_button

FONT = "times new roman"

TECH = [
    ("Language", "Python 3.12"),
    ("User interface", "Tkinter"),
    ("Face detection", "OpenCV YuNet (deep learning, finds many faces at once)"),
    ("Face recognition", "OpenCV SFace faceprints (tells look-alikes apart)"),
    ("Database", "Supabase Postgres - students and attendance, online"),
    ("Photo storage", "Supabase Storage - private, admin-only"),
    ("Security", "Admin login + Row Level Security"),
]


class Developer:
    def __init__(self, root):
        self.root = root
        self.root.geometry("1530x790+0+0")
        self.root.title("Face Recognition System - Developer")

        Label(self.root, text="DEVELOPER", font=(FONT, 35, "bold"), bg="white", fg="blue").place(
            x=0, y=0, width=1530, height=45)

        img = Image.open(asset("college_images", "dev.jpg")).resize((1530, 745), Image.Resampling.LANCZOS)
        self.photo_bg = ImageTk.PhotoImage(img)
        bg = Label(self.root, image=self.photo_bg)
        bg.place(x=0, y=45, width=1530, height=745)

        card = Frame(bg, bd=2, relief=RIDGE, bg="white")
        card.place(x=900, y=40, width=580, height=640)

        img_d = Image.open(asset("college_images", "developer.jpg")).resize((200, 200), Image.Resampling.LANCZOS)
        self.photo_dev = ImageTk.PhotoImage(img_d)
        Label(card, image=self.photo_dev, bg="white").pack(pady=(15, 5))

        Label(card, text=f"Hello, I am {config.DEVELOPER_NAME}", font=(FONT, 22, "bold"),
              bg="white", fg="darkblue").pack()
        Label(card, text=config.DEVELOPER_ROLE, font=(FONT, 15), bg="white").pack(pady=(0, 10))
        Label(card, text=f"Face Recognition Attendance System  -  version {config.APP_VERSION}",
              font=(FONT, 14, "bold"), bg="white").pack(pady=(0, 8))

        grid = Frame(card, bg="white")
        grid.pack(padx=20, pady=5, fill=X)
        for r, (k, v) in enumerate(TECH):
            Label(grid, text=k + ":", font=(FONT, 13, "bold"), bg="white", anchor=W).grid(
                row=r, column=0, sticky=W, pady=3)
            Label(grid, text=v, font=(FONT, 13), bg="white", anchor=W, wraplength=360, justify=LEFT).grid(
                row=r, column=1, sticky=W, padx=10, pady=3)

        add_home_button(self.root)


if __name__ == "__main__":
    root = Tk()
    obj = Developer(root)
    root.mainloop()
