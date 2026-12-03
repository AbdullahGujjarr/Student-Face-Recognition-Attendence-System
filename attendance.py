from tkinter import *
from tkinter import ttk, messagebox, filedialog
from datetime import date, datetime
import csv

from PIL import Image, ImageTk

import db
from config import asset
from ui_common import add_home_button

FONT = "times new roman"


class Attendance:
    def __init__(self, root):
        self.root = root
        self.root.geometry("1530x790+0+0")
        self.root.title("Face Recognition System - Attendance")

        self.var_date = StringVar(value=date.today().isoformat())
        self.var_search = StringVar()
        self.var_student = StringVar()
        self.var_total = StringVar(value="-")
        self.var_present = StringVar(value="-")
        self.var_absent = StringVar(value="-")
        self.current_day = None      # None = all dates
        self.all_rows = []           # rows of the current view, before search filter
        self.students = []

        # Background
        img = Image.open(asset("college_images", "wp2551980.jpg")).resize((1530, 790), Image.Resampling.LANCZOS)
        self.photo_bg = ImageTk.PhotoImage(img)
        bg = Label(self.root, image=self.photo_bg)
        bg.place(x=0, y=0, width=1530, height=790)

        Label(bg, text="ATTENDANCE REPORT", font=(FONT, 35, "bold"), bg="white", fg="darkgreen").place(
            x=0, y=0, width=1530, height=45)

        main = Frame(bg, bd=2, bg="white")
        main.place(x=10, y=55, width=1500, height=690)

        # ---------------- left: filters and actions ----------------
        left = LabelFrame(main, bd=2, relief=RIDGE, text="Filters & Actions", font=(FONT, 13, "bold"), bg="white")
        left.place(x=10, y=10, width=470, height=665)

        img_l = Image.open(asset("college_images", "report.jpg")).resize((450, 130), Image.Resampling.LANCZOS)
        self.photo_left = ImageTk.PhotoImage(img_l)
        Label(left, image=self.photo_left).place(x=5, y=0, width=450, height=130)

        f = Frame(left, bg="white")
        f.place(x=5, y=140, width=455, height=500)

        def label(text, row):
            Label(f, text=text, font=(FONT, 13, "bold"), bg="white").grid(row=row, column=0, sticky=W, padx=5, pady=6)

        def button(parent, text, cmd, color="blue", width=14):
            return Button(parent, text=text, command=cmd, width=width, font=(FONT, 12, "bold"),
                          bg=color, fg="white", cursor="hand2")

        label("Date (YYYY-MM-DD):", 0)
        ttk.Entry(f, textvariable=self.var_date, font=(FONT, 13), width=14).grid(row=0, column=1, sticky=W, pady=6)
        row1 = Frame(f, bg="white")
        row1.grid(row=1, column=0, columnspan=2, sticky=W, padx=5, pady=4)
        button(row1, "Today", self.show_today, width=9).grid(row=0, column=0, padx=2)
        button(row1, "Show Date", self.show_date, width=11).grid(row=0, column=1, padx=2)
        button(row1, "All Dates", self.show_all, width=11).grid(row=0, column=2, padx=2)

        label("Search name / ID / roll:", 2)
        search = ttk.Entry(f, textvariable=self.var_search, font=(FONT, 13), width=14)
        search.grid(row=2, column=1, sticky=W, pady=6)
        search.bind("<KeyRelease>", lambda e: self.apply_search())

        # Summary for the selected date
        summary = LabelFrame(f, text="Summary", font=(FONT, 12, "bold"), bg="white")
        summary.grid(row=3, column=0, columnspan=2, sticky=W + E, padx=5, pady=10)
        for col, (title, var, color) in enumerate([("Students", self.var_total, "black"),
                                                   ("Present", self.var_present, "darkgreen"),
                                                   ("Absent", self.var_absent, "darkred")]):
            Label(summary, text=title, font=(FONT, 12, "bold"), bg="white").grid(row=0, column=col, padx=28)
            Label(summary, textvariable=var, font=(FONT, 22, "bold"), fg=color, bg="white").grid(row=1, column=col)

        # Manual attendance
        manual = LabelFrame(f, text="Manual Attendance (for the date above)", font=(FONT, 12, "bold"), bg="white")
        manual.grid(row=4, column=0, columnspan=2, sticky=W + E, padx=5, pady=6)
        self.student_combo = ttk.Combobox(manual, textvariable=self.var_student, state="readonly",
                                          font=(FONT, 12), width=34)
        self.student_combo.grid(row=0, column=0, columnspan=2, padx=6, pady=6)
        button(manual, "Mark Present", self.mark_present, "darkgreen").grid(row=1, column=0, padx=6, pady=6)
        button(manual, "Delete Record", self.delete_record, "darkred").grid(row=1, column=1, padx=6, pady=6)

        button(f, "Export to CSV", self.export_csv, "#444", width=38).grid(row=5, column=0, columnspan=2,
                                                                           padx=5, pady=12)

        # ---------------- right: table ----------------
        right = LabelFrame(main, bd=2, relief=RIDGE, text="Attendance Records", font=(FONT, 13, "bold"), bg="white")
        right.place(x=490, y=10, width=995, height=665)

        self.view_title = Label(right, text="", font=(FONT, 15, "bold"), bg="white", fg="darkblue")
        self.view_title.pack(anchor=W, padx=10, pady=4)

        table = Frame(right, bd=2, relief=RIDGE)
        table.pack(fill=BOTH, expand=1, padx=6, pady=6)
        sx = ttk.Scrollbar(table, orient=HORIZONTAL)
        sy = ttk.Scrollbar(table, orient=VERTICAL)
        cols = ("id", "name", "roll", "dep", "date", "time", "status")
        self.table = ttk.Treeview(table, columns=cols, show="headings",
                                  xscrollcommand=sx.set, yscrollcommand=sy.set)
        sx.pack(side=BOTTOM, fill=X)
        sy.pack(side=RIGHT, fill=Y)
        sx.config(command=self.table.xview)
        sy.config(command=self.table.yview)
        for c, title, w in [("id", "Student ID", 90), ("name", "Name", 200), ("roll", "Roll", 90),
                            ("dep", "Department", 170), ("date", "Date", 120), ("time", "Time", 110),
                            ("status", "Status", 110)]:
            self.table.heading(c, text=title)
            self.table.column(c, width=w, anchor=W if c in ("name", "dep") else CENTER)
        self.table.tag_configure("Present", foreground="darkgreen")
        self.table.tag_configure("Absent", foreground="darkred")
        self.table.pack(fill=BOTH, expand=1)

        add_home_button(self.root)
        self.show_today()

    # ---------------- data ----------------
    def _load_students(self):
        self.students = db.fetch_students()
        self.student_combo["values"] = [f"{s['student_id']} - {s['name']}" for s in self.students]

    def _parse_date(self):
        try:
            return date.fromisoformat(self.var_date.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Enter the date as YYYY-MM-DD, e.g. 2026-12-03", parent=self.root)
            return None

    @staticmethod
    def _time(ts):
        try:
            return datetime.fromisoformat(ts).astimezone().strftime("%I:%M %p")
        except Exception:
            return "-"

    def _load(self, day):
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            self._load_students()
            records = db.fetch_attendance(day)
        except Exception as es:
            messagebox.showerror("Error", f"Could not load attendance.\nDue To: {es}", parent=self.root)
            return
        finally:
            self.root.config(cursor="")

        rows = []
        for r in records:
            s = r.get("student") or {}
            rows.append({"key": f"rec-{r['id']}", "record_id": r["id"], "id": r["student_id"],
                         "name": s.get("name", ""), "roll": s.get("roll") or "", "dep": s.get("dep", ""),
                         "date": r["day"], "time": self._time(r["marked_at"]), "status": r["status"]})
        self.current_day = day
        if day:
            present = {r["student_id"] for r in records}
            for s in self.students:
                if s["student_id"] not in present:
                    rows.append({"key": f"abs-{s['student_id']}", "record_id": None, "id": s["student_id"],
                                 "name": s["name"], "roll": s["roll"] or "", "dep": s["dep"],
                                 "date": str(day), "time": "-", "status": "Absent"})
            total = len(self.students)
            self.var_total.set(total)
            self.var_present.set(len(present))
            self.var_absent.set(max(total - len(present), 0))
            self.view_title.config(text=f"Attendance for {day.strftime('%A, %d %B %Y')}")
        else:
            self.var_total.set(len(self.students))
            self.var_present.set(len(records))
            self.var_absent.set("-")
            self.view_title.config(text=f"All attendance records ({len(records)})")
        self.all_rows = rows
        self.apply_search()

    def apply_search(self):
        q = self.var_search.get().strip().lower()
        self.table.delete(*self.table.get_children())
        for r in self.all_rows:
            if q and q not in f"{r['id']} {r['name']} {r['roll']}".lower():
                continue
            self.table.insert("", END, iid=r["key"], tags=(r["status"],),
                              values=(r["id"], r["name"], r["roll"], r["dep"], r["date"], r["time"], r["status"]))

    # ---------------- buttons ----------------
    def show_today(self):
        self.var_date.set(date.today().isoformat())
        self._load(date.today())

    def show_date(self):
        day = self._parse_date()
        if day:
            self._load(day)

    def show_all(self):
        self._load(None)

    def mark_present(self):
        if not self.var_student.get():
            messagebox.showerror("Error", "Select a student first", parent=self.root)
            return
        day = self._parse_date()
        if not day:
            return
        student_id = int(self.var_student.get().split(" - ")[0])
        try:
            db.mark_attendance(student_id, day)
        except Exception as es:
            messagebox.showerror("Error", f"Due To: {es}", parent=self.root)
            return
        self._load(day)
        messagebox.showinfo("Attendance", f"{self.var_student.get()} marked present on {day}", parent=self.root)

    def delete_record(self):
        sel = self.table.focus()
        if not sel or not sel.startswith("rec-"):
            messagebox.showerror("Error", "Select a Present record in the table to delete", parent=self.root)
            return
        vals = self.table.item(sel)["values"]
        if not messagebox.askyesno("Delete", f"Delete attendance of {vals[1]} on {vals[4]}?", parent=self.root):
            return
        try:
            db.delete_attendance(int(sel[4:]))
        except Exception as es:
            messagebox.showerror("Error", f"Due To: {es}", parent=self.root)
            return
        self._load(self.current_day)

    def export_csv(self):
        rows = [self.table.item(i)["values"] for i in self.table.get_children()]
        if not rows:
            messagebox.showerror("Error", "Nothing to export", parent=self.root)
            return
        name = f"attendance_{self.current_day or 'all'}.csv"
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".csv", initialfile=name,
                                            filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["Student ID", "Name", "Roll", "Department", "Date", "Time", "Status"])
            w.writerows(rows)
        messagebox.showinfo("Export", f"Saved {len(rows)} rows to\n{path}", parent=self.root)


if __name__ == "__main__":
    root = Tk()
    obj = Attendance(root)
    root.mainloop()
