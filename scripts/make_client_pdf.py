"""Builds docs/client/DCL_AI_Closer_How_It_Works.pdf - the client-facing explanation with a flow diagram.

    python scripts/make_client_pdf.py
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Flowable, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

OUT = Path(__file__).resolve().parent.parent / "docs" / "client" / "DCL_AI_Closer_How_It_Works.pdf"

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Sans", FONT_DIR + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Bold", FONT_DIR + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans", boldItalic="Sans-Bold")

NAVY = colors.HexColor("#0B1B3A")
BLUE = colors.HexColor("#2F5BFF")
LIGHT = colors.HexColor("#EEF2FF")
GREY = colors.HexColor("#5B6473")
LINE = colors.HexColor("#D9DEEA")
GREEN = colors.HexColor("#E7F8EF")
GREEN_D = colors.HexColor("#14804A")
RED = colors.HexColor("#FDECEC")
RED_D = colors.HexColor("#B42318")

H1 = ParagraphStyle("h1", fontName="Sans-Bold", fontSize=22, leading=27, textColor=NAVY, spaceAfter=4)
SUB = ParagraphStyle("sub", fontName="Sans", fontSize=10.5, leading=14, textColor=GREY, spaceAfter=10)
H2 = ParagraphStyle("h2", fontName="Sans-Bold", fontSize=14, leading=18, textColor=NAVY, spaceBefore=12,
                    spaceAfter=6)
BODY = ParagraphStyle("body", fontName="Sans", fontSize=10, leading=14.5, textColor=colors.black, spaceAfter=5)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11.5, textColor=GREY)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=9.2, leading=12.5, spaceAfter=0)
CELL_B = ParagraphStyle("cellb", parent=CELL, fontName="Sans-Bold")


class FlowDiagram(Flowable):
    """The whole journey of one lead, from search to the owner's YES alert."""

    def __init__(self, width):
        super().__init__()
        self.width, self.height = width, 106 * mm

    def box(self, c, x, y, w, h, title, text, fill=LIGHT, edge=BLUE, num=None):
        c.setFillColor(fill)
        c.setStrokeColor(edge)
        c.setLineWidth(1)
        c.roundRect(x, y, w, h, 6, stroke=1, fill=1)
        if num is not None:
            c.setFillColor(edge)
            c.circle(x + 9, y + h - 9, 6.5, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.setFont("Sans-Bold", 7.5)
            c.drawCentredString(x + 9, y + h - 11.6, str(num))
        c.setFillColor(NAVY)
        c.setFont("Sans-Bold", 8.6)
        c.drawCentredString(x + w / 2, y + h - 21, title)
        c.setFillColor(GREY)
        c.setFont("Sans", 7.2)
        for i, line in enumerate(text):
            c.drawCentredString(x + w / 2, y + h - 33 - i * 9, line)

    @staticmethod
    def arrow(c, x1, y1, x2, y2, color=BLUE):
        c.setStrokeColor(color)
        c.setFillColor(color)
        c.setLineWidth(1.3)
        c.line(x1, y1, x2, y2)
        import math
        a = math.atan2(y2 - y1, x2 - x1)
        p = c.beginPath()
        p.moveTo(x2, y2)
        p.lineTo(x2 - 6 * math.cos(a - 0.45), y2 - 6 * math.sin(a - 0.45))
        p.lineTo(x2 - 6 * math.cos(a + 0.45), y2 - 6 * math.sin(a + 0.45))
        p.close()
        c.drawPath(p, stroke=0, fill=1)

    def draw(self):
        c = self.canv
        W = self.width
        gap = 10
        w = (W - 3 * gap) / 4
        h = 62
        rows = [self.height - h - 4, self.height - 2 * h - 34, self.height - 3 * h - 64]
        steps = [
            ("Find", ["Searches LinkedIn every", "morning for course creators,", "coaches, consultants"]),
            ("Read the profile", ["Headline, about section", "and the post we found", "them through"]),
            ("Score with Claude AI", ["Fit + active offer, 1-10.", "Only 7+ are kept; skips", "fitness, agencies, big names"]),
            ("Connect", ["Connection request from", "your LinkedIn (+ note", "when LinkedIn allows it)"]),
            ("They accept", ["First DM goes out", "automatically: \"where do", "your students come from?\""]),
            ("They reply", ["AI answers in ~1 min:", "one line about them +", "offer of a 50-sec video"]),
            ("Video", ["Your demo video is sent", "right in the LinkedIn chat", "(when they say yes)"]),
            ("Conversation", ["Claude answers questions", "short and friendly, then", "back to the next step"]),
        ]
        # rows 1 and 2, left to right
        pos = []
        for i, (title, text) in enumerate(steps):
            r = i // 4
            x = (i % 4) * (w + gap)
            y = rows[r]
            self.box(c, x, y, w, h, title, text, num=i + 1)
            pos.append((x, y))
        for i in range(len(steps) - 1):
            x, y = pos[i]
            nx, ny = pos[i + 1]
            if i % 4 != 3:
                self.arrow(c, x + w, y + h / 2, nx, ny + h / 2)
            else:  # wrap to the next row
                self.arrow(c, x + w / 2, y, x + w / 2, ny + h + 14)
                c.setStrokeColor(BLUE)
                c.line(x + w / 2, ny + h + 14, nx + w / 2, ny + h + 14)
                self.arrow(c, nx + w / 2, ny + h + 14, nx + w / 2, ny + h)
        # row 3: outcomes
        y = rows[2]
        bw = (W - 2 * gap) / 3
        self.box(c, 0, y, bw, h, "YES  ->  email alert to you",
                 ["Bot stops for that person.", "You get an email (and WhatsApp)", "with their message: you close"],
                 fill=GREEN, edge=GREEN_D)
        self.box(c, bw + gap, y, bw, h, "No reply  ->  follow-up",
                 ["2 days after accepting: message A", "3 days after the video: one last", "message D, only once"])
        self.box(c, 2 * (bw + gap), y, bw, h, "NO  ->  stop for good",
                 ["The AI stops and never", "writes to them again", "(also on \"stop\" / \"not interested\")"],
                 fill=RED, edge=RED_D)
        lx, ly = pos[7]
        for k in range(3):
            tx = k * (bw + gap) + bw / 2
            self.arrow(c, lx + w / 2, ly, tx, y + h, color=GREY)
        # GHL band
        c.setFillColor(NAVY)
        c.roundRect(0, 2, W, 32, 6, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Sans-Bold", 8.4)
        c.drawCentredString(W / 2, 21, "Every step is saved in your GoHighLevel")
        c.setFont("Sans", 7.6)
        c.drawCentredString(W / 2, 10, "pipeline card  +  tags: invited, accepted, answered, video-sent, yes, no  "
                                       "+  notes with every message")


def bullets(items, style=BODY):
    return ListFlowable([ListItem(Paragraph(t, style), leftIndent=12, value="circle") for t in items],
                        bulletType="bullet", start="•", leftIndent=14, bulletFontName="Sans", bulletFontSize=9)


def table(rows, widths, header=True):
    data = [[Paragraph(c, CELL_B if (header and r == 0) or col == 0 else CELL) for col, c in enumerate(row)]
            for r, row in enumerate(rows)]
    t = Table(data, colWidths=widths)
    style = [("GRID", (0, 0), (-1, -1), 0.5, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
             ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), LIGHT))
    t.setStyle(TableStyle(style))
    return t


def footer(c, doc):
    c.saveState()
    c.setFont("Sans", 7.5)
    c.setFillColor(GREY)
    c.drawString(18 * mm, 10 * mm, "DCL AI Closer - how your AI sales assistant works")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    c.restoreState()


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=18 * mm, title="DCL AI Closer - How it works", author="Jasim")
    W = A4[0] - 36 * mm
    s = []
    s.append(Paragraph("DCL AI Closer", H1))
    s.append(Paragraph("Your AI sales assistant on LinkedIn - how it works, step by step. "
                       "Prepared for Alin Gebescu by Jasim.", SUB))
    s.append(Paragraph("The journey of one lead", H2))
    s.append(FlowDiagram(W))
    s.append(Spacer(1, 6))
    s.append(Paragraph("Think of AI Closer as a sales assistant that works on your LinkedIn 24/7. It finds the right "
                       "people, starts the conversation, sends your video, and tells you the moment someone wants "
                       "to buy - you only close.", BODY))

    s.append(PageBreak())
    s.append(Paragraph("Built and tuned for your business", H2))
    s.append(Paragraph("I built the backend and tuned every part of it with practical sales experience, so the "
                       "assistant behaves like a careful human sales rep, not like a spam bot:", BODY))
    s.append(bullets([
        "<b>Who to target:</b> course creators, coaches and consultants who sell to professionals, with an offer "
        "of $300+ (or apply / waitlist / book a call). It skips fitness, ASMR, hobby, beauty, AI automation "
        "builders, very big names and anyone already contacted.",
        "<b>How it judges a profile:</b> Claude AI reads the headline, the about section and the post we found them "
        "through, and scores fit and active offer from 1 to 10. Only 7+ are contacted.",
        "<b>Your exact script:</b> the AI only fills in the name, their offer and one line about their answer. "
        "Every other word is yours.",
        "<b>A quality check on every message</b> before it is sent: right name, no placeholders, no links, no "
        "repeated sentences, no pushy phrases. If a message fails, it is rewritten once; if it still fails, it "
        "goes to you instead of being sent.",
        "<b>Safety for your account:</b> daily and weekly limits, working hours only, random pauses between "
        "actions - like a real person.",
    ]))

    s.append(Paragraph("What the assistant does, step by step", H2))
    s.append(table([
        ["Step", "What happens"],
        ["1. Find", "Every morning it searches LinkedIn for people who match your ideal buyer."],
        ["2. Read", "It opens each profile and reads the headline, description (about) and the post we found "
                    "them through."],
        ["3. Decide", "Claude AI decides if they are a good fit and writes a personal angle for them."],
        ["4. Invite", "It sends a connection request from your LinkedIn. With LinkedIn Premium the request carries "
                      "your short note; on a free account LinkedIn allows only a few notes a month, so the request "
                      "goes without one and the first message follows right after they accept."],
        ["5. First message", "When they accept, the first DM goes out automatically: \"Thanks for connecting... "
                             "where do most of your students come from right now?\""],
        ["6. Reply + video offer", "When they answer, the AI replies in about a minute with one line about their "
                                   "answer, a short explanation of AI Closer ($147/month, 10 founding spots) and "
                                   "asks if it can send a 50-second video."],
        ["7. Video", "When they say yes, your demo video is sent in the LinkedIn chat. Seeing it in action is "
                     "what makes people interested."],
        ["8. Conversation", "Any other question gets a short, friendly answer, then the AI goes back to the next "
                            "step."],
        ["9. YES = alert", "When they say yes (hold a spot, price, \"I want it\"), the AI stops and you get an "
                           "email alert (and WhatsApp if set up) with their message and profile. You close."],
        ["NO = stop", "If they say no, the AI stops and never writes to them again."],
    ], [32 * mm, W - 32 * mm]))

    s.append(KeepTogether([Paragraph("The tools behind it", H2), table([
        ["Tool", "Its job"],
        ["Your LinkedIn", "Every message comes from your own account, so people talk to you."],
        ["Unipile", "The safe bridge to your LinkedIn. You connected it once with your own login - we never see "
                    "your password."],
        ["Claude AI (Anthropic)", "The brain: reads profiles, picks the right people, fills your script and "
                                  "understands replies."],
        ["GoHighLevel (GHL)", "Your CRM: every person, every message, every tag and stage - you see everything."],
        ["Our server (Railway)", "Runs everything day and night, even when your computer is off."],
    ], [42 * mm, W - 42 * mm])]))

    s.append(KeepTogether([
        Paragraph("Every day", H2),
        bullets([
            "Up to <b>20 new connection requests a day</b> (maximum 100 a week), Monday to Friday, 8:00-19:00 "
            "Bucharest time, with random pauses. You can change the number.",
            "Replies to people who write back go out any time, day or night, in about a minute.",
            "At <b>20:00</b> you get a short report: requests sent, accepted, answered, videos sent, YES and NO.",
            "In GHL every person has a card in your pipeline (Contacted, Replied, Interested, Lost) and tags: "
            "invited, accepted, answered, video-sent, yes, no.",
        ]),
    ]))

    s.append(KeepTogether([
        Paragraph("Rules the assistant never breaks", H2),
        bullets([
            "Never sends payment links and never promises anything that is not in your script.",
            "Never pretends to be human: if someone sincerely asks \"is this a bot?\", the conversation goes to you.",
            "Stops immediately for anyone who says no, stop or not interested.",
            "If you write to someone yourself on LinkedIn, the AI stops for that person and you take over.",
        ]),
    ]))

    s.append(KeepTogether([
        Paragraph("Start and stop", H2),
        table([
            ["You want to...", "How"],
            ["Start", "I switch it on for you; from then on it runs by itself."],
            ["Pause everything", "Message me \"pause the AI\" - it stops within a minute. Emergency: disconnect "
                                 "your LinkedIn in Unipile."],
            ["Stop for one person", "Just write to them yourself on LinkedIn."],
        ], [42 * mm, W - 42 * mm]),
    ]))

    s.append(KeepTogether([
        Paragraph("What I need from you to run it fully automatic", H2),
        bullets([
            "The <b>Unipile Service Key</b>, so replies are answered within about a minute, 24/7.",
            "Your <b>email</b> (and WhatsApp, optional) for YES alerts and the daily report.",
            "Optional: <b>LinkedIn Premium</b>, so every connection request can carry your personal note.",
        ]),
        Spacer(1, 8),
        Paragraph("Where to see it working now: your LinkedIn > Messages (the chat with Muhammad J. is my test - "
                  "every message there was written and sent by the AI from your account), and your GHL pipeline "
                  "\"DCL AI Closer\".", SMALL),
    ]))
    doc.build(s, onFirstPage=footer, onLaterPages=footer)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    build()
