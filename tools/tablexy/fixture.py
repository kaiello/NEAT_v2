"""Synthetic public truth. Extraction receives only the PDF, page and reviewed header depths."""
from contextlib import closing
from io import BytesIO
import pypdfium2 as pdf
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader

SIZE = (540, 620)
SCAN = [
    "Silver Meadow packing log",
    "The blue crate holds paper stars.",
    "The red crate holds cotton flags.",
    "All tickets are filed on Monday.",
    "Return empty boxes to the west gate.",
    "Green labels mark the second shelf.",
    "Keep the packing slips in order.",
    "The final check starts at noon.",
]
CAP = {2:"Figure F12: Cedar arch.", 3:"Figure F12 (continued): Cedar deck.",
       4:"Table T8: Basket loads.", 5:"Table T8 (continued): Basket loads.",
       6:"Table T9: Parcel loads."}
NOTE = "* Only for blue bins."
SPAN_RULE = "Merged cells apply to all covered headings."
# Gold tuples use zero-based, half-open local row and column ranges.
# The lower right corner on page 5 has no ruled cell, by design.
DATA = {
 4:(("West","East"),("Lime","Pine","Lime","Ash"),
    (("12","18","22*","28"),("14","20","","-"),("30-35",None,"42","50"),("31","38","45",None))),
 5:(("North","South"),("Oak","Oak","Birch","Pine"),
    (("11","15","23","27"),("17","21","24","29"),("32","37","48","55"),("36","39","52",None))),
 6:(("Bay","Mill"),("Birch","Ash","Oak","Pine"),
    (("13","19","24","28"),("16","20","","-"),("33","39","41","46"),("35","40","43","49"))),
}
X=(30,120,210,285,360,435,510)
Y=(150,195,240,285,330,375,420)

def truth(n, *, competing=False):
    zones,names,values=DATA[n]
    leaves = ("Low", "High", "Low", "High")
    if competing and n == 4:
        # Two distinct literal readings of "Low in kg" and sparse duplicate X axes.
        leaves = ("Low", "Low in kg", "High", "High")
    if competing and n == 5:
        # The last Birch lacks a Wet/High cell. Both printed labels still compete.
        names = ("Oak", "Oak", "Birch", "Birch")
        leaves = ("L", "L in kg", "Low", "High")
    if competing == "punctuated" and n == 4:
        zones, names = ("Delta", "Vale"), ("Elm", "Fir", "Elm", "Ash")
        leaves = ("Ready", "Ready?", "Hold", "Hold")
    if competing == "punctuated" and n == 5:
        zones, names = ("Ridge", "Glen"), ("Bramble", "Bramble", "Plum", "Plum")
        leaves = ("Net", "Net in kg", "Low", "Hold")
    cells=[(0,2,0,1,"Zone"),(0,2,1,2,"Tree"),(0,1,2,4,"Dry (kg)"),(0,1,4,6,"Wet (kg)"),
           (2,4,0,1,zones[0]),(4,6,0,1,zones[1])]
    cells.extend((1,2,j,j+1,s) for j,s in enumerate(leaves,2))
    for i,row in enumerate(values,2):
        cells.append((i,i+1,1,2,names[i-2]))
        for j,v in enumerate(row,2):
            if v is None or competing and (n,i,j)==(4,2,5):
                continue
            r=i+1+int(n==4 and (i,j)==(4,5))
            c=j+1+int(n==4 and (i,j)==(4,2))
            cells.append((i,r,j,c,v))
    return {(i,r,j,c): (s,(X[j],Y[i],X[c],Y[r])) for i,r,j,c,s in cells}

def draw(c,n,competing):
    c.setFont("Helvetica",16)
    if n==1:
        c.saveState()
        c.translate(270,310)
        c.rotate(3.2)
        c.translate(-270,-310)
        for k,line in enumerate(SCAN):
            c.drawString(60,530-45*k,line)
        c.restoreState()
    else:
        c.drawString(40,545,CAP[n])
    if n in (2,3):
        c.setLineWidth(2)
        c.rect(75,220,390,240)
        if n==2:
            c.arc(135,240,405,420,0,180)
            c.line(135,330,135,240)
            c.line(405,330,405,240)
        else:
            for x in range(115,440,42):
                c.line(x,260,x,420)
            c.line(115,280,409,280)
            c.line(115,400,409,400)
    if n in DATA:
        c.setLineWidth(1)
        c.setFont("Helvetica",14)
        for s,(x,t,r,b) in truth(n, competing=competing).values():
            c.rect(x,620-b,r-x,b-t)
            if s:
                c.drawCentredString((x+r)/2,620-(t+b)/2-5,s)
        if n==4:
            c.drawString(30,155,NOTE+' '+SPAN_RULE)
    c.setFont("Helvetica",14)
    c.drawString(40,35,f"Page S-{n}")

def generate(*, competing=False):
    stream=BytesIO()
    c=Canvas(stream,pagesize=SIZE,invariant=1,pageCompression=1)
    for n in range(1,7):
        if n in (4,5):
            draw(c,n,competing)
        else:
            source=BytesIO()
            a=Canvas(source,pagesize=SIZE,invariant=1)
            draw(a,n,competing)
            a.showPage()
            a.save()
            with closing(pdf.PdfDocument(source.getvalue())) as d,closing(d[0]) as p,closing(p.render(scale=3,grayscale=True)) as b:
                with b.to_pil() as im:
                    c.drawImage(ImageReader(im),0,0,*SIZE)
            if n==3:
                c.setFont("Helvetica",12)
                c.drawString(325,35,"FIELD REGISTER")
        c.showPage()
    c.save()
    return stream.getvalue()

# Independent, manually specified source-declared slots. A dash is a glyph.
# "blank" is a proven empty box. None in a declaration means no combination.
# Explicit aliases below require the printed scope rule and the verified span.
DECLARED={
    4:[["12","18","22*","28"],["14","20","blank","-"],
       ["30-35","30-35","42","50"],["31","38","45","50"]],
    5:[["11","15","23","27"],["17","21","24","29"],
       ["32","37","48","55"],["36","39","52",None]],
    6:[["13","19","24","28"],["16","20","blank","-"],
       ["33","39","41","46"],["35","40","43","49"]]
}
ROWS={4:[("West","Lime"),("West","Pine"),("East","Lime"),("East","Ash")],
      5:[("North","Oak"),("North","Oak"),("South","Birch"),("South","Pine")],
      6:[("Bay","Birch"),("Bay","Ash"),("Mill","Oak"),("Mill","Pine")]}
COLS=[("Dry (kg)","Low"),("Dry (kg)","High"),("Wet (kg)","Low"),("Wet (kg)","High")]
MERGED={(4,4,2):(4,5,2,4),(4,4,3):(4,5,2,4),(4,4,5):(4,6,5,6),(4,5,5):(4,6,5,6)}
