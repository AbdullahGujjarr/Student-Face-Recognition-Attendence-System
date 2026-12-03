from tkinter import*
from tkinter import ttk
from PIL import Image, ImageTk
from student import Student
from train import Train
from face_recognition import Face_Recognition
from attendance import Attendance
from help_desk import Help
from developer import Developer
from config import asset, DASHBOARD_URL, FACES_BUCKET
from login import ask_login
import webbrowser

class Face_Recognition_System:
    def __init__(self, root):
        self.root = root
        
        ##self.root.geometry("1000x700+0+0")
        
        self.root.geometry("1530x790+0+0")
        self.root.title("Face Recognition System")
        
        #first Image
        img = Image.open(asset("college_images", "Stanford.jpg"))
        img = img.resize((500, 130),Image.Resampling.LANCZOS)
        self.photoimg = ImageTk.PhotoImage(img)
        
        f_lbl = Label(self.root, image=self.photoimg)
        f_lbl.place(x=0, y=0, width=500, height=130)
        
    
           #second Image
        img1 = Image.open(asset("college_images", "facialrecognition.png"))
        img1 = img1.resize((500, 130),Image.Resampling.LANCZOS)
        self.photoimg1 = ImageTk.PhotoImage(img1)
        
        f_lbl = Label(self.root, image=self.photoimg1)
        f_lbl.place(x=500, y=0, width=500, height=130)
        
        
         #Third Image
        img2 = Image.open(asset("college_images", "u.jpg"))
        img2 = img2.resize((500, 130),Image.Resampling.LANCZOS)
        self.photoimg2 = ImageTk.PhotoImage(img2)
        
        f_lbl = Label(self.root, image=self.photoimg2)
        f_lbl.place(x=1000, y=0, width=550, height=130)
        
        
        
           #background Image
        img3 = Image.open(asset("college_images", "wp2551980.jpg"))
        img3 = img3.resize((1530, 710),Image.Resampling.LANCZOS)
        self.photoimg3 = ImageTk.PhotoImage(img3)
        
        bg_img = Label(self.root, image=self.photoimg3)
        bg_img.place(x=0, y=130, width=1530, height=710)
        
        
        
        title_lbl = Label(bg_img, text="Face Recognition Attendence System Software ", font=("times new roman", 35, "bold"), bg="white", fg="red")
        
        title_lbl.place(x=0, y=0, width=1530, height=45)
        
        
        #student button
        img4 = Image.open(asset("college_images", "gettyimages-1022573162.jpg"))
        img4 = img4.resize((220, 220),Image.Resampling.LANCZOS)
        self.photoimg4 = ImageTk.PhotoImage(img4)
        
        b1=Button(bg_img, image=self.photoimg4, command=self.student_details, cursor="hand2")
        b1.place(x=200, y=100, width=220, height=220)
        
        b1_1=Button(bg_img, text="Student Details", command=self.student_details, cursor="hand2",font=("times new roman", 15, "bold"), bg="darkblue", fg="white")
        b1_1.place(x=200, y=300, width=220, height=40)
        
        
        
        
        #Detect Face button
        img5 = Image.open(asset("college_images", "face_detector1.jpg"))
        img5 = img5.resize((220, 220),Image.Resampling.LANCZOS)
        self.photoimg5 = ImageTk.PhotoImage(img5)
        
        b1=Button(bg_img, image=self.photoimg5, cursor="hand2", command=self.face_data)
        b1.place(x=500, y=100, width=220, height=220)
        
        b1_1=Button(bg_img, text="Face Detector", cursor="hand2", command=self.face_data,font=("times new roman", 15, "bold"), bg="darkblue", fg="white")
        b1_1.place(x=500, y=300, width=220, height=40)
        
        
        
        
        #Attendence button
        img6 = Image.open(asset("college_images", "report.jpg"))
        img6 = img6.resize((220, 220),Image.Resampling.LANCZOS)
        self.photoimg6 = ImageTk.PhotoImage(img6)
        
        b1=Button(bg_img, image=self.photoimg6, cursor="hand2", command=self.attendance_data)
        b1.place(x=800, y=100, width=220, height=220)
        
        b1_1=Button(bg_img, text="Attendance", cursor="hand2", command=self.attendance_data,font=("times new roman", 15, "bold"), bg="darkblue", fg="white")
        b1_1.place(x=800, y=300, width=220, height=40)
        
        
        
        
        
        #Help Desk button
        img7 = Image.open(asset("college_images", "help.jpg"))
        img7 = img7.resize((220, 220),Image.Resampling.LANCZOS)
        self.photoimg7 = ImageTk.PhotoImage(img7)
        
        b1=Button(bg_img, image=self.photoimg7, cursor="hand2", command=self.help_data)
        b1.place(x=1100, y=100, width=220, height=220)
        
        b1_1=Button(bg_img, text="Help Desk", cursor="hand2", command=self.help_data,font=("times new roman", 15, "bold"), bg="darkblue", fg="white")
        b1_1.place(x=1100, y=300, width=220, height=40)
        
        
        
        
        
        
        #Train button
        img8 = Image.open(asset("college_images", "Train.jpg"))
        img8 = img8.resize((220, 220),Image.Resampling.LANCZOS)
        self.photoimg8 = ImageTk.PhotoImage(img8)
        
        b1=Button(bg_img, image=self.photoimg8, cursor="hand2", command=self.train_data,)
        b1.place(x=200, y=380, width=220, height=220)
        
        b1_1=Button(bg_img, text="Train data", cursor="hand2", command=self.train_data,font=("times new roman", 15, "bold"), bg="darkblue", fg="white")
        b1_1.place(x=200, y=580, width=220, height=40)
        
        
        
        
        
        #Photos button
        img9 = Image.open(asset("college_images", "photos.jpg"))
        img9 = img9.resize((220, 220),Image.Resampling.LANCZOS)
        self.photoimg9 = ImageTk.PhotoImage(img9)
        
        b1=Button(bg_img, image=self.photoimg9, cursor="hand2", command=self.open_img)
        b1.place(x=500, y=380, width=220, height=220)
        
        b1_1=Button(bg_img, text="Photos", cursor="hand2", command=self.open_img,font=("times new roman", 15, "bold"), bg="darkblue", fg="white")
        b1_1.place(x=500, y=580, width=220, height=40)
        
        
        
        
        
        #Developer button
        img10 = Image.open(asset("college_images", "Team-Management-Software-Development.jpg"))
        img10 = img10.resize((220, 220),Image.Resampling.LANCZOS)
        self.photoimg10 = ImageTk.PhotoImage(img10)
        
        b1=Button(bg_img, image=self.photoimg10, cursor="hand2", command=self.developer_data)
        b1.place(x=800, y=380, width=220, height=220)
        
        b1_1=Button(bg_img, text="Developer", cursor="hand2", command=self.developer_data,font=("times new roman", 15, "bold"), bg="darkblue", fg="white")
        b1_1.place(x=800, y=580, width=220, height=40)
        
        
        
        
        
        
        
        #Exit button
        img11 = Image.open(asset("college_images", "exit.jpg"))
        img11 = img11.resize((220, 220),Image.Resampling.LANCZOS)
        self.photoimg11 = ImageTk.PhotoImage(img11)
        
        b1=Button(bg_img, image=self.photoimg11, cursor="hand2", command=self.root.destroy)
        b1.place(x=1100, y=380, width=220, height=220)

        b1_1=Button(bg_img, text="Exit", cursor="hand2", command=self.root.destroy,font=("times new roman", 15, "bold"), bg="darkblue", fg="white")
        b1_1.place(x=1100, y=580, width=220, height=40)
        
        
        
        
        
    def open_img(self):
       # Face photos are stored online in the private Supabase "faces" bucket
       webbrowser.open(f"{DASHBOARD_URL}/storage/buckets/{FACES_BUCKET}")
        
        
        
        
        
        #Function Buttons
    def student_details(self):
       self.new_window=Toplevel(self.root)
       self.new_window.page=Student(self.new_window)   # window keeps its page (and pictures) alive
       
       
       
       
    def train_data(self):
       self.new_window=Toplevel(self.root)
       self.new_window.page=Train(self.new_window)   # window keeps its page (and pictures) alive 
       
       
       
       
    def attendance_data(self):
       self.new_window=Toplevel(self.root)
       self.new_window.page=Attendance(self.new_window)   # window keeps its page (and pictures) alive
       
       
    def help_data(self):
       self.new_window=Toplevel(self.root)
       self.new_window.page=Help(self.new_window)   # window keeps its page (and pictures) alive
       
       
    def developer_data(self):
       self.new_window=Toplevel(self.root)
       self.new_window.page=Developer(self.new_window)   # window keeps its page (and pictures) alive
       
       
    def face_data(self):
       self.new_window=Toplevel(self.root)
       self.new_window.page=Face_Recognition(self.new_window)   # window keeps its page (and pictures) alive 
   










if __name__ == "__main__":
    root = Tk()
    root.withdraw()
    if ask_login(root):
        root.deiconify()
        obj = Face_Recognition_System(root)
        root.mainloop()
    else:
        root.destroy()