"""A small robot with a speech bubble. Other threads talk to it through `events`."""
import queue, tkinter as tk

events = queue.Queue()  # ("mood", name) or ("say", text) or ("clear", "")
CLEAR = "#ff00ff"       # this colour is see-through on Windows

def run():
    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-transparentcolor", CLEAR)
    w, h = 320, 300
    root.geometry(f"{w}x{h}+{root.winfo_screenwidth()-w-10}+{root.winfo_screenheight()-h-60}")
    c = tk.Canvas(root, width=w, height=h, bg=CLEAR, highlightthickness=0)
    c.pack()
    state = {"mood": "idle", "text": "", "tick": 0, "angry_until": 0}

    def eye(x, mood, blink):
        if mood == "happy":
            c.create_arc(x-12, 196, x+12, 220, start=0, extent=180, style="arc", outline="#7df9ff", width=4)
        elif blink:
            c.create_line(x-10, 208, x+10, 208, fill="#7df9ff", width=4)
        else:
            r = 13 if mood == "listening" else 9
            dy = -5 if mood == "thinking" else 0
            c.create_oval(x-r, 208-r+dy, x+r, 208+r+dy, fill="#7df9ff", outline="")

    def draw():
        while not events.empty():
            kind, value = events.get()
            if kind == "mood":
                state["mood"] = value
                if value == "angry":
                    state["angry_until"] = state["tick"] + 60  # about 6 seconds
            elif kind == "say":
                state["text"] = (state["text"] + value)[-220:]
            else:
                state["text"] = ""
        state["tick"] += 1
        t, mood = state["tick"], state["mood"]
        if t < state["angry_until"]:
            mood = "angry"
        c.delete("all")
        if state["text"]:
            label = c.create_text(160, 100, text=state["text"], width=270,
                                  anchor="s", font=("Segoe UI", 11), fill="#222")
            x1, y1, x2, y2 = c.bbox(label)
            box = c.create_rectangle(x1-12, y1-10, x2+12, y2+10, fill="white", outline="#5b7cfa", width=2)
            c.tag_lower(box, label)
        c.create_line(230, 165, 230, 145, fill="#5b7cfa", width=4)
        c.create_oval(222, 133, 238, 149, fill="#ff6b9a" if mood == "listening" and t % 6 < 3 else "#ffd166", outline="")
        c.create_oval(170, 160, 290, 270, fill="#e5484d" if mood == "angry" else "#5b7cfa", outline="")
        c.create_oval(182, 180, 278, 250, fill="#1c2340", outline="")
        eye(208, mood, t % 30 == 0)
        eye(252, mood, t % 30 == 0)
        if mood == "angry":
            c.create_line(194, 188, 220, 198, fill="#ff6b6b", width=5)
            c.create_line(266, 188, 240, 198, fill="#ff6b6b", width=5)
        elif mood == "sad":
            c.create_line(194, 196, 218, 188, fill="#7df9ff", width=4)
            c.create_line(266, 196, 242, 188, fill="#7df9ff", width=4)
        for x in (192, 268):
            c.create_oval(x-7, 224, x+7, 232, fill="#ff6b9a", outline="")
        if mood == "talking" and t % 4 < 2:
            c.create_oval(222, 226, 238, 242, fill="#7df9ff", outline="")
        elif mood in ("sad", "angry"):
            c.create_arc(216, 232, 244, 250, start=0, extent=180, style="arc", outline="#7df9ff", width=3)
        else:
            c.create_arc(216, 220, 244, 240, start=180, extent=180, style="arc", outline="#7df9ff", width=3)
        root.after(100, draw)

    draw()
    root.mainloop()
