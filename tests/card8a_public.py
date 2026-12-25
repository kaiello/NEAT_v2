"""Card 8A. Independently reviewed public NASA Systems Engineering Handbook windows.

Official edition records list public distribution and permit public use.
NASA/SP-2007-6105 Rev1: https://ntrs.nasa.gov/citations/20080008301
NASA/SP-2016-6105 Rev 2: https://ntrs.nasa.gov/citations/20170001761
The second original is the NASA Langley copy. Its byte and page pins apply
only to that file. No equivalence to another download is assumed.

Only these two viewer pages were rendered in Poppler at 144 dpi. Approximate
boxes include outer labels and callouts and exclude captions, running heads
and body text. Both pages are unrotated 612 x 792 points. Hand-read pixel
bounds (left, top, right, bottom) are approximately (144,110,1152,816)
and (176,362,1146,1128). Convert to PDF points from the bottom left.
Keep the printed caption text, including the first PDF's nonbreaking hyphen.
The common lookup name uses an ASCII hyphen. No document bytes are bundled.
"""

PUBLIC = {
    "r1": dict(
        url="https://ntrs.nasa.gov/api/citations/20080008301/downloads/20080008301.pdf",
        sha256="2ebf1107089417d1b31d79e2cfbd7e742194a0647edb18503ad45e87319bf02b",
        size=8936698,
        pages=[23],
        page_count=360,
        gold=[dict(page=23, kind="figure", name="2.1-1",
                   caption="Figure 2.1\u20111 The systems engineering engine",
                   box=[72, 384, 576, 737], continued=False, label="5")],
    ),
    "r2": dict(
        url="https://essp.larc.nasa.gov/EVI-5/pdf_files/NASA-SP-2016-6105-Rev2.pdf",
        sha256="f464a17e43d0078668be7550dff1045d02b2dbfd962a85b31323137e0a489fb1",
        size=4210670,
        pages=[19],
        page_count=356,
        gold=[dict(page=19, kind="figure", name="2.1-1",
                   caption="Figure 2.1-1 The Systems Engineering Engine (NPR 7123.1)",
                   box=[88, 228, 573, 611], continued=False, label="6")],
    ),
}
