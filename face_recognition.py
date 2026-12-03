from tkinter import*
from tkinter import ttk
from PIL import Image, ImageTk
from tkinter import messagebox
import cv2
import numpy as np
import db
from config import asset
from face_engine import FaceEngine, Gallery, FaceTracker, UNSURE
from ui_common import add_home_button, open_camera, show_frame, close_camera


class Face_Recognition:
    def __init__(self, root):
        self.root = root
        
        ##self.root.geometry("1000x700+0+0")
        
        self.root.geometry("1530x790+0+0")
        self.root.title("Face Recognition System")
        
        
        title_lbl = Label(self.root, text="FACE RECOGNITION SYSTEM ", font=("times new roman", 35, "bold"), bg="white", fg="green")
        
        title_lbl.place(x=0, y=0, width=1530, height=45)
        
        
        
        #First image
        img_top = Image.open(asset("college_images", "face_detector1.jpg"))
        img_top = img_top.resize((650, 700),Image.Resampling.LANCZOS)
        self.photoimg_top = ImageTk.PhotoImage(img_top)
        
        f_lbl = Label(self.root, image=self.photoimg_top)
        f_lbl.place(x=0, y=55, width=650, height=700)
        
        
        #Second Image
        img_bottom = Image.open(asset("college_images", "facial_recognition_system_identification_digital_id_security_scanning_thinkstock_858236252_3x3-100740902-large.jpg"))
        img_bottom = img_bottom.resize((950, 700),Image.Resampling.LANCZOS)
        self.photoimg_bottom = ImageTk.PhotoImage(img_bottom)
        
        f_lbl = Label(self.root, image=self.photoimg_bottom)
        f_lbl.place(x=650, y=55, width=950, height=700)
        
        
        #Face detector button
        b1_1=Button(f_lbl, text="Detect Your Face",cursor="hand2", command=self.face_recog,font=("times new roman", 18, "bold"), bg="darkgreen", fg="white")
        b1_1.place(x=365, y=620, width=200, height=40)
        
        
        
        
        
        add_home_button(self.root)
        
        
    #Face Recognition: recognises every person in the frame at the same time
    def face_recog(self):
        # Load students, faceprints and models once (data comes from online storage)
        try:
            students={s["student_id"]: s for s in db.fetch_students()}
            ids,feats=db.load_embeddings()
            gallery=Gallery(ids,feats)
            engine=FaceEngine()
        except Exception as es:
            messagebox.showerror("Error", f"Could not load data. Click Train Data first.\nDue To: {str(es)}", parent=self.root)
            return

        tracker=FaceTracker()
        marked=set()
        GREEN,ORANGE,RED,WHITE=(60,180,75),(0,165,255),(40,40,220),(255,255,255)

        def draw_label(img,x,y,w,lines,color):
            font,scale,th=cv2.FONT_HERSHEY_SIMPLEX,0.6,2
            line_h=24
            box_w=max([w]+[cv2.getTextSize(t,font,scale,th)[0][0]+12 for t in lines])
            top=max(y-line_h*len(lines)-6,0)
            cv2.rectangle(img,(x,top),(x+box_w,top+line_h*len(lines)+6),color,-1)
            for k,t in enumerate(lines):
                cv2.putText(img,t,(x+6,top+line_h*(k+1)-4),font,scale,WHITE,th)

        try:
            video_cap=open_camera()
        except Exception as es:
            messagebox.showerror("Error", str(es), parent=self.root)
            return
        WINDOW="Face Recognition - click X or press Esc / Enter to close"
        while True:
            ret,img=video_cap.read()
            if not ret:
                messagebox.showerror("Error","Could not read from the camera", parent=self.root)
                break

            faces=engine.detect(img)
            boxes=[tuple(int(v) for v in f[:4]) for f in faces]
            results=gallery.match_all([engine.embed(img,f) for f in faces]) if faces else []
            stable=tracker.update(boxes,results)

            present=[]
            for (x,y,w,h),(_,score),label in zip(boxes,results,stable):
                student=students.get(label) if isinstance(label,int) else None
                if student:
                    color=GREEN
                    lines=[f"Name: {student['name']}",
                           f"Roll: {student['roll'] or '-'}   ID: {label}",
                           f"Dept: {student['dep']}   Match: {int(score*100)}%"]
                    present.append(student["name"])
                    if label not in marked:
                        try:
                            db.mark_attendance(label)
                            marked.add(label)
                        except Exception as es:
                            print("Attendance not saved:", es)
                elif label==UNSURE:
                    color,lines=ORANGE,["Not sure - look at camera"]
                elif label=="checking":
                    color,lines=ORANGE,["Checking..."]
                else:
                    color,lines=RED,["Unknown Face"]
                cv2.rectangle(img,(x,y),(x+w,y+h),color,3)
                draw_label(img,x,y,w,lines,color)

            # Top banner: everyone recognised right now
            banner=f"Faces: {len(faces)}   Present: {', '.join(present) if present else '-'}   (Esc = close)"
            cv2.rectangle(img,(0,0),(img.shape[1],32),(30,30,30),-1)
            cv2.putText(img,banner,(10,22),cv2.FONT_HERSHEY_SIMPLEX,0.6,WHITE,2)
            if show_frame(WINDOW,img,self.root):
                break
        close_camera(video_cap)
        if marked:
            names=", ".join(students[s]["name"] for s in marked if s in students)
            messagebox.showinfo("Attendance", f"Marked present today: {names}", parent=self.root)


if __name__ == "__main__":
    root = Tk()
    obj = Face_Recognition(root)
    root.mainloop()
    
    