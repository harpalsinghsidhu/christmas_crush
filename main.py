import math 
import os 
import random
import struct 
import wave
from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window 
from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle, Triangle, Quad
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label 
from kivy.uix.widget import Widget 

N = 7
MOVES = 30 
COLORS = [(.9, .1, .15), (.1, .7, .3), (1, .8, .1), (.45, .75, 1), (.75, .4, .95), (1, .5, .1)]


RATE = 22050


def write_tone(path, notes, dur=.18):
    """Bell-like notes (sine + octave overone) with a fast decay."""
    n = int(RATE * dur)
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        for f in notes:
            w.writeframes(b"".join(struct.pack("<h", int(9000 * math.exp(-5.0 * i / n) * (
                math.sin(6.283 * f * i / RATE) + .4 * math.sin(12.566 * f * i / RATE))))
                for i in range(n)))
                
                
def make_sounds(folder):
    defs = {"bonk": ([140], .15), "end": ([523, 659, 784, 1047], .25)}
    for k in range(1, 9):  # combo chimes rise a whole step each chain
        defs["c%d" % k] = ([660 * 1.122 ** (k - 1)], .2)
    snd = {}
    for name, (notes, dur) in defs.items():
        path = os.path.join(folder, name + ".wav")
        if not os.path.exists(path):
            write_tone(path, notes, dur)
        snd[name] = SoundLoader.load(path)
    return snd
    
    
class Board(Widget):
    def __init__(self, hud, **kw):
        super().__init__(**kw)
        self.hud = hud
        self.busy = False
        self.start = None
        try:
            self.sounds = make_sounds(App.get_running_app().user_data_dir)
        except Exception:
            self.sounds = {}  # game still works silently if audio fails
        self.bind(pos=self.draw, size=self.draw)
        self.new_game()
        
    # ---------------- game logic ---------------
    def new_game(self):
        self.score, self.moves, self.combo = 0, MOVES, 0
        self.g = [[random.randrange(6) for _ in range(N)] for _ in range(N)]
        while True:  # re-roll matched cells so we start with no matches
            m = self.find()
            if not m:
                break 
            for r, c in m:
                self.g[r][c] = random.randrange(6)
        self.busy = False
        self.update_hud()
        self.draw()
        
    def find(self):
        g, m = self.g, set()
        for r in range(N):
            for c in range(N):
                v = g[r][c]
                if v < 0:
                    continue
                if c < N - 2 and g[r][c + 1] == v == g[r][c + 2]:
                    m |= {(r, c), (r, c + 1), (r, c + 2)}
                if r < N - 2 and g[r + 1][c] == v == g[r + 2][c]:
                    m |= {(r, c), (r + 1, c), (r + 2, c)}
        return m
        
    def swap(self, a, b, back=False):
        g = self.g
        g[a[0]][a[1]], g[b[0]][b[1]] = g[b[0]][b[1]], g[a[0]][a[1]]
        self.draw()
        if back:
            self.busy = False
            return 
        self.busy = True
        if self.find():
            self.moves -= 1
            self.combo = 0
            Clock.schedule_once(self.clear_step, .25)
        else:
            self.snd("bonk")
            Clock.schedule_once(lambda dt: self.swap(a, b, True), .2)
            
    def snd(self, name):
        s = self.sounds.get(name)
        if s:
            s.stop()
            s.play()
            
    def clear_step(self, dt):
        m = self.find()
        if not m:
            self.busy = False
            self.update_hud()
            if self.moves <= 0:
                self.snd("end")
            return 
        self.combo += 1
        self.snd("c%d" % min(self.combo, 8))
        self.score += len(m) * 10 * self.combo 
        for r, c in m:
            self.g[r][c] = -1
        self.update_hud()
        self.draw()
        Clock.schedule_once(self.drop_step, .25)
        
    def drop_step(self, dt):
        for c in range(N):
            col = [self.g[r][c] for r in range(N) if self.g[r][c] >= 0]
            col += [random.randrange(6) for _ in range(N - len(col))]
            for r in range(N):
                self.g[r][c] = col[r]
        self.draw()
        Clock.schedule_once(self.clear_step, .25)
        
    def update_hud(self):
        t = "Score %d     Moves %d" % (self.score, self.moves)
        if self.moves <= 0 and not self.busy:
            t = "Merry Christmas! Score %d\nTap to play again" % self.score
        self.hud.text = t
        
    # --------------- touch (swipe a tile)---------------
    def cell(self, pos):
        c = int((pos[0] - self.ox) // self.s)
        r = int((pos[1] - self.oy) // self.s)
        return (r, c) if 0 <= r < N and 0 <= c < N else None
        
    def on_touch_down(self, t):
        if self.busy:
            return True
        if self.moves <= 0:
            self.new_game()
            return True
        self.start = self.cell(t.pos)
        return True
        
    def on_touch_up(self, t):
        a, self.start = self.start, None
        if self.busy or not a:
            return 
        dx, dy = t.x - t.opos[0], t.y - t.opos[1]
        if max(abs(dx), abs(dy)) < self.s * .3:
            return
        if abs(dx) > abs(dy):
            b = (a[0], a[1] + (1 if dx > 0 else -1))
        else:
            b = (a[0] + (1 if dy > 0 else -1), a[1])
        if 0 <= b[0] < N and 0 <= b[1] < N:
            self.swap(a, b)
            
    # ------------ drawing -----------------
    def draw(self, *a):
        self.canvas.clear()
        s = min(self.width, self.height) / N
        self.s = s
        self.ox = self.x + (self.width - s * N) / 2
        self.oy = self.y + (self.height - s * N) / 2
        with self.canvas:
            Color(0, .12, .06, .85)
            RoundedRectangle(pos=(self.ox, self.oy), size=(s * N, s * N), radius=[16])
            for r in range(N):
                for c in range(N):
                    v = self.g[r][c]
                    if v >= 0:
                        p = s * .14
                        self.piece(v, self.ox + c * s + p, self.oy + r * s + p, s - 2 * p)
                        
    def piece(self, v, x, y, d):
        Color(*COLORS[v])
        if v == 0:    # ornament
            Ellipse(pos=(x, y), size=(d, d))
            Color(1, 1, 1, .6)
            Ellipse(pos=(x + d * .2, y + d * .55), size=(d * .22, d * .22))
        elif v == 1:  # tree
            Triangle(points=[x, y + d * .3, x + d, y + d * .3, x + d / 2, y + d])
            Color(.45, .25, .1)
            Rectangle(pos=(x + d * .4, y), size=(d * .2, d * .2))
        elif v == 2:  # star
            Triangle(points=[x, y + d * .3, x + d, y + d * .3, x + d / 2, y + d])
            Triangle(points=[x, y + d * .7, x + d, y + d * .7, x + d / 2, y])
        elif v == 3:  # snowball
            Ellipse(pos=(x, y), size=(d, d))
            Color(1, 1, 1)
            Ellipse(pos=(x + d * .25, y + d * .25), size=(d * .5, d * .5))
        elif v == 4:  # diamond bauble
            Quad(points=[x + d / 2, y, x + d, y + d / 2, x + d / 2, y + d, x, y + d / 2])
        else:         # gift
            Rectangle(pos=(x, y), size=(d, d * .9))
            Color(1, 1, 1)
            Rectangle(pos=(x + d * .42, y), size=(d * .16, d * .9))
            Rectangle(pos=(x, y + d * .37), size=(d, d * .16))
            
            
class ChristmasCrush(App):
    def build(self):
        Window.clearcolor = (.45, .04, .08, 1)
        root = BoxLayout(orientation="vertical", padding=10, spacing=8)
        root.add_widget(Label(text="Christmas Crush", font_size="30sp", bold=True,
                        color=(1, .9, .4, 1), size_hint_y=.1))
        hud = Label(font_size="20sp", size_hint_y=.12, halign="center")
        root.add_widget(hud)
        root.add_widget(Board(hud))
        return root
        
        
ChristmasCrush().run()

        
