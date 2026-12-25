"""Render the repository's canonical THINKING.md and its shared diagrams.

Dependencies: reportlab, pymupdf. Run from any directory.
"""
from pathlib import Path
import html
import os
import re
import math
import fitz
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'docs/assets'
NAVY = '#142C49'
TEAL = '#087F8C'
MUTED = '#52647A'
FONT_DIR = Path(os.environ.get('THINKING_FONT_DIR', 'C:/Windows/Fonts'))
for name, filename in [('Body', 'arial.ttf'), ('Body-Bold', 'arialbd.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / filename)))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Body-Bold', italic='Body', boldItalic='Body-Bold')


def diagram(filename, height, boxes, edges):
    """Draw clear, reproducible architecture artwork and export a shared PNG."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    pdf = ASSETS / (filename + '.pdf')
    c = canvas.Canvas(str(pdf), pagesize=(720, height))
    c.setFillColor(colors.HexColor('#F4F7FB'))
    c.roundRect(0, 0, 720, height, 12, fill=1, stroke=0)
    for points in edges:
        c.setStrokeColor(colors.HexColor(MUTED))
        c.setLineWidth(1.5)
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            c.line(x1, y1, x2, y2)
        x1, y1 = points[-2]
        x2, y2 = points[-1]
        angle = math.atan2(y2-y1, x2-x1)
        for offset in (-0.5, 0.5):
            c.line(x2, y2, x2-7*math.cos(angle+offset), y2-7*math.sin(angle+offset))
    for x, y, w, h, title, subtitle in boxes:
        c.setFillColor(colors.white)
        c.setStrokeColor(colors.HexColor('#CBD7E5'))
        c.roundRect(x, y, w, h, 7, fill=1, stroke=1)
        c.setFillColor(colors.HexColor(NAVY))
        c.setFont('Body-Bold', 12)
        c.drawCentredString(x+w/2, y+h-20, title)
        c.setFont('Body', 10)
        c.setFillColor(colors.HexColor(MUTED))
        for i, line in enumerate(subtitle.split('\n')):
            c.drawCentredString(x+w/2, y+h-36-i*13, line)
    c.save()
    with fitz.open(pdf) as d:
        d[0].get_pixmap(matrix=fitz.Matrix(2, 2)).save(ASSETS / (filename + '.png'))


def make_diagrams():
    diagram('system-architecture', 262, [
        (18, 180, 182, 64, 'Owner + lender portals', 'React / TypeScript / Vite\nIntended host: Vercel'),
        (255, 180, 210, 64, 'FastAPI access boundary', 'Session + membership\nCurrent category permissions'),
        (520, 180, 182, 64, 'Groq model API', 'Permitted tool schemas\nExplanation from tool results'),
        (255, 96, 210, 62, 'Validated tools + finance', 'Pydantic / deterministic Python\nInteger paise + Decimal'),
        (520, 96, 182, 62, 'Bounded orchestrator', 'Role prompt / limits\nVerified evidence to UI'),
        (18, 12, 182, 62, 'Tally XML import', 'DefusedXML / exact references\nIdempotent import'),
        (255, 12, 210, 62, 'Neon PostgreSQL', 'SQLAlchemy / psycopg 3\nAccounting + consent + audit'),
        (520, 12, 182, 62, 'Backend deployment', 'Render / Alembic migrations\nSecrets held server-side'),
    ], [
        [(200, 212), (255, 212)], [(465, 195), (490, 195), (490, 127), (520, 127)],
        [(611, 158), (611, 180)], [(520, 118), (465, 118)],
        [(360, 180), (360, 158)], [(360, 96), (360, 74)],
        [(200, 43), (255, 43)], [(520, 43), (465, 43)],
    ])
    diagram('ai-answer-flow', 100, [
        (12, 19, 128, 64, 'Question', 'Owner or lender\nRole-specific prompt'),
        (154, 19, 128, 64, 'Access check', 'Membership + consent\nAllowed tool schemas'),
        (296, 19, 128, 64, 'Tool execution', 'Validate arguments\nCheck allowed set'),
        (438, 19, 128, 64, 'Code calculates', 'Database evidence\nFinancial functions'),
        (580, 19, 128, 64, 'Answer on screen', 'AI explanation\nVisible tool results'),
    ], [[(140, 51), (154, 51)], [(282, 51), (296, 51)], [(424, 51), (438, 51)], [(566, 51), (580, 51)]])


def inline(text):
    text = html.escape(text)
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'`([^`]+)`', r'<font color="#087F8C">\1</font>', text)
    return text


def build():
    make_diagrams()
    width, height = A4
    usable = width - 80
    styles = {
        'body': ParagraphStyle('body', fontName='Body', fontSize=9, leading=12.3, textColor=colors.HexColor(NAVY), spaceAfter=5),
        'h1': ParagraphStyle('h1', fontName='Body-Bold', fontSize=24, leading=28, textColor=colors.HexColor(NAVY), spaceAfter=6),
        'h2': ParagraphStyle('h2', fontName='Body-Bold', fontSize=18, leading=22, textColor=colors.HexColor(TEAL), spaceBefore=5, spaceAfter=9, keepWithNext=True),
        'h3': ParagraphStyle('h3', fontName='Body-Bold', fontSize=10.5, leading=14, textColor=colors.HexColor(TEAL), spaceBefore=5, spaceAfter=5, keepWithNext=True),
        'cell': ParagraphStyle('cell', fontName='Body', fontSize=8.5, leading=11.2, textColor=colors.HexColor(NAVY)),
        'caption': ParagraphStyle('caption', fontName='Body', fontSize=7.4, leading=10, textColor=colors.HexColor(MUTED), spaceAfter=7),
    }
    story = []
    lines = (ROOT / 'THINKING.md').read_text(encoding='utf-8-sig').splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line:
            continue
        if line == '<!-- pagebreak -->':
            story.append(PageBreak())
        elif line.startswith('|'):
            rows = [line]
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(lines[i].strip())
                i += 1
            data = []
            for row in rows:
                if re.fullmatch(r'[|\s:\-]+', row):
                    continue
                cells = [cell.strip() for cell in row.strip('|').split('|')]
                data.append([Paragraph(inline('**'+cell+'**' if not data else cell), styles['cell']) for cell in cells])
            table = Table(data, colWidths=[usable*.25, usable*.75], repeatRows=1, hAlign='LEFT')
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#DCECF0')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#F3F6FA'), colors.white]),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                ('TOPPADDING', (0, 0), (-1, -1), 4.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
                ('LINEBELOW', (0, 0), (-1, -1), .3, colors.HexColor('#D6DFE9')),
            ]))
            story.extend([table, Spacer(1, 7)])
        elif line.startswith('!['):
            match = re.fullmatch(r'!\[(.*?)\]\((.*?)\)', line)
            path = ROOT / match[2]
            im = Image(str(path))
            im.drawHeight = usable * im.imageHeight / im.imageWidth
            im.drawWidth = usable
            story.extend([im, Spacer(1, 4), Paragraph(inline(match[1]), styles['caption'])])
        else:
            style = 'body'
            for prefix, candidate in [('### ', 'h3'), ('## ', 'h2'), ('# ', 'h1')]:
                if line.startswith(prefix):
                    line, style = line[len(prefix):], candidate
                    break
            if line.startswith('- '):
                line = '• ' + line[2:]
            story.append(Paragraph(inline(line), styles[style]))

    def furniture(c, doc):
        c.setTitle('Horizon Credit AI | Credit Note, AI Architecture and Design Decisions')
        c.setAuthor('Horizon Credit AI')
        c.setFillColor(colors.HexColor(TEAL))
        c.rect(0, height-9, width, 9, fill=1, stroke=0)
        c.setFont('Body-Bold', 8)
        c.setFillColor(colors.HexColor(MUTED))
        c.drawString(40, height-32, 'HORIZON / CREDIT AI')
        c.setFont('Body', 8)
        c.drawRightString(width-40, height-32, 'PRODUCT CHALLENGE  •  DECEMBER 2026')
        c.setStrokeColor(colors.HexColor('#D6DFE9'))
        c.line(40, 37, width-40, 37)
        c.setFont('Body', 7.5)
        c.drawString(40, 23, 'Shree Ganesh Polymers  |  Data as of 29 Nov 2026')
        c.drawRightString(width-40, 23, f'{doc.page}')

    output = ROOT / 'docs/Horizon_Credit_AI_Thinking.pdf'
    doc = SimpleDocTemplate(str(output), pagesize=A4, rightMargin=40, leftMargin=40, topMargin=49, bottomMargin=48)
    doc.build(story, onFirstPage=furniture, onLaterPages=furniture)
    with fitz.open(output) as pdf:
        print(f'Generated {output} ({len(pdf)} pages)')
        if len(pdf) != 3:
            raise RuntimeError('Expected three pages; review content length and layout.')


if __name__ == '__main__':
    build()
