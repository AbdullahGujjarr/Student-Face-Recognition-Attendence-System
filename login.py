from tkinter import *
from tkinter import ttk, messagebox

import db


def ask_login(root):
    """Show a modal admin login window. Returns True once signed in."""
    win = Toplevel(root)
    win.title("Admin Login - Face Recognition System")
    win.geometry("400x260+560+260")
    win.resizable(False, False)
    result = {"ok": False}

    Label(win, text="Admin Login", font=("times new roman", 22, "bold"), fg="darkblue").pack(pady=15)
    form = Frame(win)
    form.pack()
    Label(form, text="Email:", font=("times new roman", 13, "bold")).grid(row=0, column=0, sticky=W, pady=6)
    email = ttk.Entry(form, font=("times new roman", 13), width=26)
    email.grid(row=0, column=1, pady=6)
    Label(form, text="Password:", font=("times new roman", 13, "bold")).grid(row=1, column=0, sticky=W, pady=6)
    password = ttk.Entry(form, font=("times new roman", 13), width=26, show="*")
    password.grid(row=1, column=1, pady=6)

    def submit(event=None):
        if not email.get() or not password.get():
            messagebox.showerror("Error", "Enter email and password", parent=win)
            return
        win.config(cursor="watch")
        win.update()
        try:
            db.sign_in(email.get().strip(), password.get())
            result["ok"] = True
            win.destroy()
        except Exception as es:
            win.config(cursor="")
            messagebox.showerror("Login failed", str(es), parent=win)

    Button(win, text="Login", command=submit, width=15, font=("times new roman", 13, "bold"),
           bg="darkblue", fg="white", cursor="hand2").pack(pady=15)
    win.bind("<Return>", submit)
    win.protocol("WM_DELETE_WINDOW", win.destroy)
    email.focus_set()
    win.grab_set()
    root.wait_window(win)
    return result["ok"]
