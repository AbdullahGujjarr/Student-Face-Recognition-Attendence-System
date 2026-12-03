"""Shared helpers for every page: Home button and camera windows that close properly."""
from tkinter import Button

import cv2

CLOSE_KEYS = (13, 27, ord("q"), ord("Q"))   # Enter, Esc, Q


def add_home_button(win):
    """Top-right 'Home' button (and Esc key) that closes this page and returns to the home page."""
    btn = Button(win, text="⌂  Home", command=win.destroy, cursor="hand2",
                 font=("times new roman", 14, "bold"), bg="#1f6f43", fg="white",
                 activebackground="#2e8b57", activeforeground="white", bd=0)
    btn.place(relx=1.0, x=-20, y=6, anchor="ne", width=120, height=34)
    btn.lift()
    win.bind("<Escape>", lambda e: win.destroy())
    return btn


def open_camera(index=0):
    """Open the webcam. DirectShow opens and releases much faster on Windows
    (the default driver can hang when the camera window is closed)."""
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap.release()
        cap = cv2.VideoCapture(index)
    if not cap.isOpened():
        raise RuntimeError("Could not open the camera. Close other apps using it and try again.")
    return cap


def show_frame(window_name, frame, tk_root=None):
    """Show a camera frame. Returns True when the user wants to close the window:
    clicked its X, or pressed Enter / Esc / Q."""
    cv2.imshow(window_name, frame)
    key = cv2.waitKey(1) & 0xFF
    if tk_root is not None:
        try:
            tk_root.update_idletasks()        # keep the app window painted (no "Not responding")
        except Exception:
            pass
    if key in CLOSE_KEYS:
        return True
    try:
        return cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) < 1
    except cv2.error:
        return True


def close_camera(cap):
    if cap is not None:
        cap.release()
    cv2.destroyAllWindows()
    for _ in range(3):                         # let OpenCV actually remove the windows
        cv2.waitKey(1)
