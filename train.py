from tkinter import*
from tkinter import ttk
from PIL import Image, ImageTk
from tkinter import messagebox
import cv2
import numpy as np
import db
from config import asset
from face_engine import FaceEngine
from ui_common import add_home_button, close_camera


class Train:
    def __init__(self, root):
        self.root = root
        
        ##self.root.geometry("1000x700+0+0")
        
        self.root.geometry("1530x790+0+0")
        self.root.title("Face Recognition System")
        
        
        
        title_lbl = Label(self.root, text="TRAIN DATA SET ", font=("times new roman", 35, "bold"), bg="white", fg="red")
        
        title_lbl.place(x=0, y=0, width=1530, height=45)
        
        
        
        img_top = Image.open(asset("college_images", "facialrecognition.png"))
        img_top = img_top.resize((1530, 325),Image.Resampling.LANCZOS)
        self.photoimg_top = ImageTk.PhotoImage(img_top)
        
        f_lbl = Label(self.root, image=self.photoimg_top)
        f_lbl.place(x=0, y=55, width=1530, height=325)
        
        
        
        #Train button
        b1_1=Button(self.root, text="TRAIN DATA", command=self.train_classifier, cursor="hand2",font=("times new roman", 30, "bold"), bg="red", fg="white")
        b1_1.place(x=0, y=380, width=1530, height=60)
        
        
        
        
        img_bottom = Image.open(asset("college_images", "photos.jpg"))
        img_bottom = img_bottom.resize((1530, 325),Image.Resampling.LANCZOS)
        self.photoimg_bottom = ImageTk.PhotoImage(img_bottom)
        
        f_lbl = Label(self.root, image=self.photoimg_bottom)
        f_lbl.place(x=0, y=440, width=1530, height=325)
        
        
        
        
        
        
        add_home_button(self.root)
        
        
    def train_classifier(self):
        self.root.config(cursor="watch")
        self.root.update()
        try:
            # Download every face photo from online storage (kept in memory only)
            names=db.list_faces()
            if not names:
                messagebox.showerror("Error","No face photos found online. Take photo samples first.", parent=self.root)
                return
            
            engine=FaceEngine()
            feats=[]
            ids=[]
            skipped=0
            for name, data in db.download_faces(names):
                img=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
                feat=None if img is None else engine.embed_photo(img)
                if feat is None:
                    skipped+=1          # blurry photo or no face visible
                    continue
                feats.append(feat)
                ids.append(int(name.split(".")[1]))   # user.<student_id>.<n>.jpg
                cv2.imshow("Training",img)
                cv2.waitKey(1)
                self.root.update_idletasks()
            close_camera(None)
            if not feats:
                messagebox.showerror("Error","No faces could be read from the photos. Retake photo samples.", parent=self.root)
                return
            
            #Save every student's faceprints online
            db.save_embeddings(ids,feats)
            msg=f"Data Set Trained Successfully\n{len(feats)} photos, {len(set(ids))} students"
            if skipped:
                msg+=f"\n{skipped} photos skipped (no clear face)"
            messagebox.showinfo("Success",msg, parent=self.root)
        except Exception as es:
            close_camera(None)
            messagebox.showerror("Error", f"Due To: {str(es)}", parent=self.root)
        finally:
            self.root.config(cursor="")


if __name__ == "__main__":
    root = Tk()
    obj = Train(root)
    root.mainloop()
    
    