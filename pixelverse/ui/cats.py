import random

from PySide6.QtGui import QColor

SIT = ["..........B...B.", "..........BB.BB.", "..........BBBBB.", "..........BEBEB.",
       "..........BBNBB.", ".B.......BBBBB..", "B.......BBWWB...", "B.....BBBBWWB...",
       ".B...BBBBBBBB...", "..BBBBBBBBBBB...", ".....BB....BB..."]
WALK = ["...........B...B", "...........BB.BB", "...........BBBBB", "B..........BEBEB",
        "B..........BBNBB", ".B........BBBBB.", "..BBBBBBBBBBBB..", "...BBBBBBBBBBB..",
        "...BBBBBBBBBBB..", "...BB.......BB..", "...BB.......BB.."]
STEP = WALK[:9] + ["....BB.....BB...", "....BB.....BB..."]

# speaker: 0 Feroon (black), 1 Mini (orange), 2 Spicy (orange and white)
TALKS = [[(1, "فيرون، مين أكتر وحدة بنحبها؟"), (0, "آية طبعاً."), (2, "أنا بحبها أكتر!")],
         [(2, "وين آية؟ اشتقتلها"), (0, "استني، هلأ بتيجي."), (1, "بحضّرلها حضن كبير.")],
         [(1, "أنا قعدت ع الكيبورد."), (0, "كمان مرة؟!"), (1, "كان دافي.")],
         [(0, "شو نحضر اليوم؟"), (2, "إشي فيه بسّات."), (1, "وإشي فيه أكل!")],
         [(2, "I love Aya so much."), (1, "Not more than me!"), (0, "...I love her the most.")]]
LINES = {
    "Feroon": ["آية... بحبك كتير.", "أنا هادي، بس قلبي معك.", "خليكي شوي، القعدة معك حلوة.",
               "قرأتي إشي اليوم؟", "I was watching the window for you."],
    "Mini": ["آيووو! بحبك قد الدنيا!", "يلا نلعب!", "مين أحلى وحدة؟ آية!",
             "خلّصتي إشي اليوم؟ لازم نحتفل!", "I did NOT push that mug."],
    "Spicy": ["آية حبيبتي، دلليني.", "بحبك كتير كتير!", "هاد الكرسي صار إلي.",
              "شغّليلنا أغنية حلوة.", "Aya is my favorite human."]}
REPLIES = {("hi", "hello", "hey", "مرحبا", "هاي"): "أهلين! اشتقنالكم.",
           ("love", "cute", "بحبك", "بحبكم"): "وإحنا بنحب آية كتير كتير!",
           ("movie", "show", "watch", "فيلم", "مسلسل"): "افتحي التلفزيون، وأنا عليّ البوشار.",
           ("music", "song", "اغنية", "أغنية"): "السماعات! شغّلي إشي هادي.",
           ("game", "play", "لعبة"): "يلا نلعب، أنا اللاعب التاني.",
           ("book", "read", "كتاب"): "الكتب ع الرف اليمين.",
           ("sad", "tired", "زعلانة", "تعبانة"): "تعالي اقعدي معنا شوي، واحكي لصاحبتك كمان."}


class Cat:
    def __init__(self, name, x, y):
        self.name, self.x, self.y = name, x, y
        self.target, self.facing, self.say, self.ticks = x, 1, "", 0

    def speak(self, text):
        self.say, self.ticks, self.target = text, 40, self.x

    def tick(self):
        self.ticks = max(0, self.ticks - 1)
        if not self.ticks:
            self.say = ""
        if abs(self.target - self.x) > 1:
            self.facing = 1 if self.target > self.x else -1
            self.x += self.facing
        elif not self.ticks and random.random() < 0.015:
            self.target = random.randint(10, 280)

    def color(self, c, i, j):
        if c == "E":
            return "#f2d64b"
        if c == "N":
            return "#f29bb0"
        if self.name == "Feroon":
            return "#f3e6da" if c == "W" else "#1d1826"
        if self.name == "Spicy" and (c == "W" or j >= 8 or i < 2 or (i in (12, 13) and j < 6)):
            return "#f7f1e6"
        return "#f5d9b0" if c == "W" else "#e8872f"

    def draw(self, p, frame):
        moving = abs(self.target - self.x) > 1
        art = (WALK if frame % 4 < 2 else STEP) if moving else SIT
        for j, line in enumerate(art):
            for i, c in enumerate(line if self.facing > 0 else line[::-1]):
                if c != ".":
                    p.fillRect(int(self.x) + i * 2, self.y + j * 2, 2, 2, QColor(self.color(c, i, j)))


class Cats:
    def __init__(self):
        self.all = [Cat("Feroon", 40, 150), Cat("Mini", 140, 155), Cat("Spicy", 240, 148)]
        self.queue, self.wait = [], 90

    def tick(self):
        for cat in self.all:
            cat.tick()
        if any(c.say for c in self.all):
            return
        if self.queue:
            index, text = self.queue.pop(0)
            for cat in self.all:
                cat.target = cat.x
            self.all[index].speak(text)
        else:
            self.wait -= 1
            if self.wait <= 0:
                self.queue = list(random.choice(TALKS))
                self.wait = 150

    def reply(self, message):
        words = message.lower().split()
        answer = next((r for keys, r in REPLIES.items() if any(k in words for k in keys)),
                      "مياو؟ بس أكيد بنحبك.")
        for cat in self.all:
            cat.say, cat.ticks = "", 0
        speaker = random.randrange(3)
        self.queue = [(speaker, answer), ((speaker + 1) % 3, "وأنا كمان بحب آية!")]
