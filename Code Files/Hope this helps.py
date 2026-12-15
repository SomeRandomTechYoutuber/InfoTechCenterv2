import tkinter as tk
import threading
import queue
import time

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Thread-Safe Tkinter")
        
        # 1. Create a thread-safe queue
        self.ui_queue = queue.Queue()
        
        self.status_label = tk.Label(root, text="Ready", width=30)
        self.status_label.pack(pady=10)
        
        self.start_btn = tk.Button(root, text="Start Background Task", command=self.start_worker)
        self.start_btn.pack(pady=10)
        
        # 2. Start polling the queue on the main thread
        self.poll_queue()

    def start_worker(self):
        self.start_btn.config(state="disabled")
        # daemon=True ensures the thread stops if the user closes the window
        worker = threading.Thread(target=self.background_task, daemon=True)
        worker.start()

    def background_task(self):
        """Runs in a separate thread. NEVER call tkinter methods here!"""
        for step in range(1, 6):
            time.sleep(1)  # Simulate heavy work / network call
            # 3. Send instructions/data to the queue instead of updating widgets
            self.ui_queue.put(("progress", f"Processing step {step}/5..."))
        
        self.ui_queue.put(("done", "Task Complete!"))

    def poll_queue(self):
        """Runs on the main thread. Safe to update tkinter widgets here."""
        try:
            while True:
                # Non-blocking check for new messages
                msg_type, payload = self.ui_queue.get_nowait()
                
                if msg_type == "progress":
                    self.status_label.config(text=payload)
                elif msg_type == "done":
                    self.status_label.config(text=payload)
                    self.start_btn.config(state="normal")
                    
        except queue.Empty:
            # No more messages right now; move on
            pass
        
        # 4. Schedule this check again in 100ms
        self.root.after(100, self.poll_queue)

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()