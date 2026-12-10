"""Writes data/docs/weather-station.pdf (a minimal text PDF, standard library only)."""
from pathlib import Path

LINES = [
    "Kestrel Ridge Weather Station",
    "",
    "The weather station was installed in 2008 on a 30 metre mast above the lower car park.",
    "It records wind speed, humidity, temperature and sky brightness every 60 seconds.",
    "The lowest temperature ever recorded at the station was minus 27 degrees Celsius,",
    "on 9 February 2012. The strongest wind gust was 188 kilometres per hour.",
    "The summit averages 212 clear nights per year.",
    "Sensor calibration is carried out every April by the engineering team.",
]


def build(lines: list[str]) -> bytes:
    text = "BT /F1 11 Tf 50 780 Td 16 TL " + " ".join(f"({line}) Tj T*" for line in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(text)} >>\nstream\n{text}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


if __name__ == "__main__":
    target = Path(__file__).resolve().parent.parent / "data" / "docs" / "weather-station.pdf"
    target.write_bytes(build(LINES))
    print(f"wrote {target}")
