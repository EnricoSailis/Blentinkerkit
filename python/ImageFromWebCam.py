import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import cv2  # For camera management
from PIL import Image, ImageTk  # To convert images for Tkinter
import os
import matplotlib
matplotlib.use("TkAgg")  # Ensure the chart's graphical compatibility with Tkinter
import matplotlib.pyplot as plt

class CameraApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Acquisition from External Camera")
        self.root.geometry("900x550")
        
        # State variables for OpenCV
        self.cap = None  # It will contain the object cv2.VideoCapture
        self.is_camera_on = False


        # Internal state variables
        self.pil_image = None      


        # --- 1. MAIN LAYOUT: LEFT PANEL (MENU) ---
        self.left_panel = tk.Frame(self.root, width=280, bg="#2c3e50", padx=10, pady=10)
        self.left_panel.pack(side=tk.LEFT, fill=tk.Y)
        self.left_panel.pack_propagate(False)

        # --- 2. MAIN LAYOUT: RIGHT PANEL (CONTENT) ---
        self.view_panel = tk.Frame(self.root, bg="#e0e0e0")
        self.view_panel.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH, padx=10, pady=10)

        # --- 3. RIGHT PANEL ELEMENTS (PLACEHOLDER/VIDEO) ---
        self.image_label = tk.Label(self.view_panel, text="No camera connected", 
                                    bg="#e0e0e0", fg="#7f8c8d", font=("Arial", 14))
        self.image_label.pack(expand=True, fill=tk.BOTH)

        # --- 4. LEFT PANEL ELEMENTS (BUTTONS) ---
        self.menu_title = tk.Label(self.left_panel, text="CONTROL PANEL", 
                                   bg="#2c3e50", fg="#ecf0f1", font=("Arial", 12, "bold"))
        self.menu_title.pack(pady=(0, 20))

        # Camera ON/OFF Button
        self.btn_camera = tk.Button(self.left_panel, text="Start Streaming", 
                                    bg="#2ecc71", fg="#000000", font=("Arial", 11, "bold"),
                                    bd=0, height=2, command=self.toggle_camera)
        self.btn_camera.pack(fill=tk.X, pady=5)


       # Button to take photos and lock them in the window (Initially DISABLED)
        self.btn_snap_2 = tk.Button(self.left_panel, text="Snap and Lock Photos", 
                                  bg="#34495e", fg="white", font=("Arial", 11, "bold"),
                                  bd=0, height=2, state=tk.DISABLED, command=self.take_snapshot)
        self.btn_snap_2.pack(fill=tk.X, pady=5)


        # Button for analyzing the photo with Matplotlib (Initially DISABLED)
        self.btn_analizza = tk.Button(self.left_panel, text="Photo Color Analysis",
                                      command=self.analizza_image, bg="#34495e", fg="#3498db", font=("Arial", 11, "bold"),
                                      bd=0, height=2, state=tk.DISABLED)
        self.btn_analizza.pack(fill=tk.X, pady=5)


        # Button to Save Photos (Initially DISABLED)
        self.btn_save = tk.Button(self.left_panel, text="Save Photo", 
                                  bg="#34495e", fg="white", font=("Arial", 11, "bold"),
                                  bd=0, height=2, state=tk.DISABLED, command=self.save_snapshot)
        self.btn_save.pack(fill=tk.X, pady=5)


        # Handling a clean close of the operating system window
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)


    def toggle_camera(self):
        """Manages the turning on and off of the camera"""
        if not self.is_camera_on:
            # Attempts to open the PC's USB camera (index 0)
            self.cap = cv2.VideoCapture(0)
            
            if not self.cap.isOpened():
                messagebox.showerror("Errore", "Unable to access the camera!")
                return
            
            self.is_camera_on = True
            self.btn_camera.config(text="Stop Streaming", bg="#e74c3c")

            # Let’s activate the "Snap and Lock" button to capture photos on the fly!
            self.btn_snap_2.config(state=tk.NORMAL, bg="#2ecc71", fg="#000000")
            self.view_panel.config(bg="#ffffff")



            # DISABLE the "Analyze photos with Matplotlib" button
            self.btn_analizza.config(state=tk.DISABLED, bg="#34495e")
            
            
            # Disable the button for saving the photo
            self.btn_save.config(state=tk.DISABLED, bg="#34495e")

            
            # Start the frame update loop
            self.update_video_stream()
        else:
            self.is_camera_on = False
            self.btn_camera.config(text="Start Streaming", bg="#2ecc71")

            # DISABLE the Snap and Lock Photo button
            self.btn_snap_2.config(state=tk.DISABLED, bg="#34495e")

            
            # Release the webcam hardware resource
            if self.cap:
                self.cap.release()
            
            self.image_label.config(text="No camera connected", image="", bg="#e0e0e0", fg="#7f8c8d")
            self.view_panel.config(bg="#e0e0e0")
            
            
    def update_video_stream(self):
        """Capture a frame from OpenCV, convert it and display it in the Label"""
        if self.is_camera_on and self.cap:
            ret, frame = self.cap.read()
            if ret:
                # 1. Flips the image (optional but convenient)
                frame = cv2.flip(frame,-1)
                
                # 2. OpenCV uses BGR, Tkinter wants RGB. Let’s convert!
                cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # 3. Let's convert the OpenCV array into a PIL Image object.
                img = Image.fromarray(cv2image)
                
                # 4. We convert the PIL image to the final PhotoImage format for Tkinter
                imgtk = ImageTk.PhotoImage(image=img)
                
                # 5. We apply the image to the label
                self.image_label.imgtk = imgtk  # Maintains a reference in memory (prevents garbage collection)
                self.image_label.config(image=imgtk, bg="#ffffff")
            
            # Call this function after 15 milliseconds (~60 stable FPS)
            self.root.after(15, self.update_video_stream)
            

    def take_snapshot(self):
        """Captures the current frame and freezes it in the window"""
        if self.is_camera_on and self.cap:
            ret, frame = self.cap.read()
            if ret:
                # 1. Flips the image (optional but convenient)
                frame = cv2.flip(frame, -1)
                
                # 2. OpenCV uses BGR, Tkinter wants RGB. Let’s convert!
                cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # 3. Let's convert the OpenCV array into a PIL Image object.
                img = Image.fromarray(cv2image)

                # 4. Let's save the PIL image for potential color analysis.
                self.pil_image = img

                
                # 5. We convert the PIL image to the final PhotoImage format for Tkinter
                imgtk = ImageTk.PhotoImage(image=img)


                # 6. Let's block the camera stream
                
                self.is_camera_on = False
                self.btn_camera.config(text="Start Streaming", bg="#2ecc71")


                # DISABLE the Snap and Lock Photo button
                self.btn_snap_2.config(state=tk.DISABLED, bg="#34495e")


                # Let's activate the photo analysis button using Matplotlib
                self.btn_analizza.config(state=tk.NORMAL, bg="#2ecc71", fg="#000000")
                self.view_panel.config(bg="#ffffff")

            
                # LET'S ENABLE the Save Photo button 
                self.btn_save.config(state=tk.NORMAL, bg="#2ecc71", fg="#000000")
                self.view_panel.config(bg="#ffffff")
               
                
                # 6. We apply the image to the label
                self.image_label.imgtk = imgtk  # Maintains a reference in memory (prevents garbage collection)
                self.image_label.config(image=imgtk, bg="#ffffff")

 
    def analizza_image(self):
        if self.pil_image:
            plt.figure("Photo Color Analysis")
            preview_img = self.pil_image.copy()
            plt.imshow(preview_img)
            plt.show()

    
    def save_snapshot(self):
        """Captures the current frame and saves it to a file"""
        ret, frame = self.cap.read()
        if ret:
            # Flips the image (optional but convenient)
            frame = cv2.flip(frame, -1)
            filename = "snapshot.jpg"
            # Save the image to your computer using OpenCV
            cv2.imwrite(filename, frame)
            messagebox.showinfo("Success", f"Image saved successfully as '{filename}'!")

            

    def on_closing(self):
        """Ensures that the camera turns off if the user closes the app suddenly"""
        if self.is_camera_on and self.cap:
            self.cap.release()
        self.root.destroy()


# Application execution
if __name__ == "__main__":
    root = tk.Tk()
    app = CameraApp(root)
    root.mainloop()
