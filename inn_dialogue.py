"""Talk at the near table. One paid round can give several entries, or one tale in passages."""
from dataclasses import dataclass
import re

import pygame

import desk_art

from sailing import GOSSIP_PRICE, LORE, SEADOGS
from ui import BRASS_LIGHT, INK, INK_SOFT, PARCHMENT, PARCHMENT_EDGE, RUBRIC, text, wrap

TALES = {item["title"]: item for item in LORE["tales"]}
OPENINGS = {
    "merchant": ("A merchant", "He nudges the bench out with his boot.",
                 "Stand me a cup of wine and I’ll tell you what they’re paying back home."),
    "sailor": ("A sailor", "He draws his sea bag under the bench to make room.",
               "Just come ashore, captain? Fetch us an ale and I’ll tell you what I’ve heard."),
    "seadog": ("An old seadog", "The old man draws a crooked line through the crumbs on the table.",
               "Have you time for a tale, captain? My throat’s a little dry."),
}


def passages(title, words):
    """Keep the original words, including when reading an older save."""
    tale = TALES.get(title)
    if not tale or words != " ".join(tale["words"].split()):
        return [words]
    sentences = re.split(r"(?<=[.!?]) +", words)
    first, second = tale["passages"]
    cuts = (0, first, first + second, len(sentences))
    return [" ".join(sentences[a:b]) for a, b in zip(cuts, cuts[1:]) if b > a]


@dataclass
class Passage:
    title: str
    direction: str
    words: str
    entry: tuple | None = None
    quoted: bool = True


def invitation(guest):
    return Passage(*OPENINGS["seadog" if guest in SEADOGS else guest])


class Conversation:
    def __init__(self, guest, lines, tale, voyage):
        self.guest = guest
        self.index = self.furthest = 0
        self.tale = tale is not None
        self.started = voyage.hours
        self.duration = voyage.port_hours
        self.pages = []
        if tale:
            title, words, _ = tale
            directions = ["He sets down his cup and leans in.", *TALES[title]["pauses"]]
            self.pages = [Passage(title, beat, part, lines[0][0])
                          for beat, part in zip(directions, passages(title, words))]
        elif guest in SEADOGS:
            self.pages.append(Passage("An old seadog", "He nods to you over his cup.",
                                      "You’ve heard all my tales of these waters, captain."))
        else:
            for entry, spoken in lines:
                if guest == "merchant":
                    beat = ("As you rise, he catches your sleeve." if self.pages else
                            "The wine comes. He waits until the serving girl is out of earshot, then leans in.")
                elif entry[1] == "news":
                    beat = "His voice drops. He has word from another port."
                elif not spoken:
                    beat = "Talk turns to the signs of the coming winter."
                else:
                    beat = "He warms his hands around the cup and looks out towards the water."
                self.pages.append(Passage(OPENINGS[guest][0], beat, spoken or entry[2], entry, bool(spoken)))

    @property
    def current(self):
        return self.pages[self.index]

    def move(self, step):
        self.index = max(0, self.index + step)
        self.furthest = max(self.index, self.furthest)
        return self.index < len(self.pages)

    def time_step(self, voyage, limit):
        # The full charge remains on the voyage if the player leaves or saves halfway through.
        if self.tale:
            until = self.started + self.duration * (self.furthest + 1) / len(self.pages)
            return min(limit, max(0, until - voyage.hours))
        return limit


def choices(box, conversation, fonts):
    labels = [("buy", f"B   Stand a round  ·  {GOSSIP_PRICE} coins")]
    if conversation:
        last = conversation.index == len(conversation.pages) - 1
        labels = [("next", "1   Thank him" if last else "1   Listen on")]
        if conversation.index:
            labels.append(("back", "2   Previous"))
        if conversation.current.entry:
            labels.append(("read", "L   Read in ledger"))
    x = box.left + 38
    for action, label in labels:
        rect = pygame.Rect(x, box.bottom - 90, fonts["body"].size(label)[0] + 52, 57)
        yield rect, action, label
        x = rect.right + 18


def draw(canvas, box, fonts, guest, conversation, cursor, coins):
    page = conversation.current if conversation else invitation(guest)
    x, right = box.left + 4, box.right - 4
    y = box.top + 10
    label = "An old seadog’s tale" if conversation and conversation.tale else "The near table"
    text(canvas, fonts["heading"], label, (x, y), RUBRIC)
    note = f"{coins:,} coins in hand"
    if conversation and len(conversation.pages) > 1:
        kind = "Passage" if conversation.tale else "Item"
        note = f"{kind} {conversation.index + 1} of {len(conversation.pages)}"
    elif not conversation and guest in SEADOGS:
        note = "Allow two or three hours"
    text(canvas, fonts["italic"], note, (right, y), INK_SOFT, "topright")
    desk_art.fitted(canvas, fonts["market_title"], page.title, (x, y + 80), right - x, INK)
    y += 132
    for line in wrap(fonts["narration"], page.direction, right - x):
        text(canvas, fonts["narration"], line, (x, y), RUBRIC)
        y += fonts["narration"].get_linesize()
    y += 14
    words = f"“{page.words}”" if page.quoted else page.words
    for font in (fonts["speech"], fonts["body"], fonts["small"]):
        lines = wrap(font, words, right - x)
        if y + len(lines) * font.get_linesize() <= box.bottom - 104:
            break
    for line in lines:
        text(canvas, font, line, (x, y))
        y += font.get_linesize()
    rule = box.bottom - 102
    pygame.draw.line(canvas, PARCHMENT_EDGE, (x, rule), (right, rule), 2)
    cx = box.centerx
    pygame.draw.polygon(canvas, desk_art.BRONZE, [(cx, rule - 9), (cx + 9, rule), (cx, rule + 9), (cx - 9, rule)])
    for rect, action, label in choices(box, conversation, fonts):
        primary = action in ("next", "buy")
        fill = BRASS_LIGHT if rect.collidepoint(cursor) else INK if primary else PARCHMENT
        pygame.draw.rect(canvas, fill, rect)
        pygame.draw.rect(canvas, INK, rect, 2)
        text(canvas, fonts["body"], label, rect.center, PARCHMENT if fill == INK else INK, "center")
