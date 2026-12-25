"""R01/R02. Optional synthetic linearized PDFs, authored from blank pages only."""
from io import BytesIO
import os
import subprocess
import sys


def original(revision=0, *, copy=True, locked=False, stream=False) -> bytes:
    """Run the fixed fixture writer in an explicitly selected pikepdf interpreter."""
    if (type(revision) is not int or revision not in (0, 2, 6)
            or any(type(x) is not bool for x in (copy, locked, stream))
            or not revision and (locked or not copy)):
        raise ValueError("invalid synthetic fixture options")
    python = os.environ.get("NEAT_LINEAR_FIXTURE_PYTHON", "")
    if not os.path.isabs(python):
        raise ValueError("set NEAT_LINEAR_FIXTURE_PYTHON to the absolute test interpreter path")
    flags = [str(int(x)) for x in (revision, copy, locked, stream)]
    return subprocess.run([python, "-I", "-B", __file__, *flags], check=True, timeout=15,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout


def _write(revision, copy, locked, stream):
    import pikepdf as p

    output = BytesIO()
    with p.Pdf.new() as pdf:
        font = p.Dictionary(Type=p.Name.Font, Subtype=p.Name.Type1, BaseFont=p.Name.Helvetica)
        for n, text in enumerate(("Sample strips.", "A1: Green strip."), 1):
            page = pdf.add_blank_page(page_size=(280, 210))
            page.Resources = p.Dictionary(Font=p.Dictionary(F1=font))
            page.Contents = pdf.make_stream(
                f"BT /F1 11 Tf 16 184 Td (Page {n}) Tj 0 -26 Td ({text}) Tj ET".encode("ascii"))
        security = False
        if revision:
            rights = p.Permissions(extract=copy, modify_form=False, modify_annotation=False, modify_other=False)
            security = p.Encryption(owner="fixture-owner", user="fixture" if locked else "", R=revision,
                                    allow=rights, aes=revision == 6, metadata=revision == 6)
        mode = p.ObjectStreamMode.generate if stream else p.ObjectStreamMode.disable
        pdf.save(output, linearize=True, object_stream_mode=mode, encryption=security)
    return output.getvalue()


if __name__ == "__main__":
    _, rev, extract, required, streams = sys.argv
    sys.stdout.buffer.write(_write(int(rev), extract == "1", required == "1", streams == "1"))
