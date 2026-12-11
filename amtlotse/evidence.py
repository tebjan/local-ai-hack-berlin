"""Local upload preflight. Page metadata supplies no field-level evidence."""

import hashlib
import re
import shutil
import subprocess
import sys
from io import BytesIO
from tempfile import TemporaryFile

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_PAGES = 10
MAX_PAGE_PIXELS = 20_000_000
MAX_JOB_PIXELS = 60_000_000
PDF_RENDER_DPI = 150
_PARSER_OUTPUT_LIMIT = 64 * 1024
_PARSER_MEMORY_LIMIT = 512 * 1024 * 1024
_PARSER_CPU_SECONDS = 3
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_PNG_END = b"\x00\x00\x00\x00IEND\xae\x42\x60\x82"
_MAGIC = {
    "application/pdf": b"%PDF-",
    "image/png": _PNG_MAGIC,
    "image/jpeg": b"\xff\xd8\xff",
}


def _check_pixels(width, height):
    if width <= 0 or height <= 0:
        raise ValueError("Page dimensions could not be verified.")
    if width * height > MAX_PAGE_PIXELS:
        raise ValueError("A page exceeds the 20 megapixel limit.")


def _read_image(data, mime):
    try:
        from PIL import Image, ImageFile
    except ImportError:
        return "PILLOW_UNAVAILABLE"

    image_format, end = ("PNG", _PNG_END) if mime == "image/png" else ("JPEG", b"\xff\xd9")
    if not data.endswith(end) or ImageFile.LOAD_TRUNCATED_IMAGES:
        raise ValueError("Image integrity could not be verified.")

    try:
        with Image.open(BytesIO(data), formats=[image_format]) as image:
            width, height = image.size
            if width * height > MAX_PAGE_PIXELS:
                return "PAGE_TOO_LARGE"
            if getattr(image, "n_frames", 1) != 1 or image.get_format_mimetype() == "image/apng":
                raise ValueError("Only single-frame images are supported.")
            image.verify()
        # PNG verification checks chunk integrity. Loading also verifies the pixel stream.
        with Image.open(BytesIO(data), formats=[image_format]) as image:
            image.load()
    except (OSError, SyntaxError, EOFError, OverflowError, Image.DecompressionBombError):
        raise ValueError("Image integrity or dimensions could not be verified.") from None
    return f"{width} {height}"


def _parser_output(command, data, failure, *, env=None):
    # File-backed output is capped by the child. Parser diagnostics stay private.
    try:
        with TemporaryFile() as output, TemporaryFile() as errors:
            result = subprocess.run(
                command, input=data, stdout=output, stderr=errors,
                env=env, timeout=5, check=False,
            )
            if result.returncode or errors.tell() or output.tell() >= _PARSER_OUTPUT_LIMIT:
                raise ValueError(failure)
            output.seek(0)
            return output.read(_PARSER_OUTPUT_LIMIT)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError(failure) from None


def _image_page(data, mime):
    failure = "Image integrity or dimensions could not be verified within preflight limits."
    output = _parser_output([sys.executable, __file__, mime], data, failure)
    if output == b"PILLOW_UNAVAILABLE\n":
        raise ValueError("Image preflight requires a local Pillow installation.")
    if output == b"PAGE_TOO_LARGE\n":
        raise ValueError("A page exceeds the 20 megapixel limit.")
    dimensions = re.fullmatch(rb"([0-9]{1,8}) ([0-9]{1,8})\n", output)
    if not dimensions:
        raise ValueError(failure)
    width, height = map(int, dimensions.groups())
    _check_pixels(width, height)
    return {"page": 1, "width_px": width, "height_px": height}


def _pdf_info(data):
    pdfinfo = shutil.which("pdfinfo")
    prlimit = shutil.which("prlimit")
    if not pdfinfo or not prlimit:
        raise ValueError("PDF preflight requires local pdfinfo and prlimit tools.")
    command = [
        prlimit, f"--as={_PARSER_MEMORY_LIMIT}", f"--cpu={_PARSER_CPU_SECONDS}",
        f"--fsize={_PARSER_OUTPUT_LIMIT}", "--core=0", "--",
        pdfinfo, "-f", "1", "-l", str(MAX_PAGES + 1), "-box", "-",
    ]
    return _parser_output(
        command, data, "PDF page geometry could not be verified within preflight limits.",
        env={"LC_ALL": "C"},
    )


def _rendered_edge_upper_bound(hundredths_of_a_point):
    # Each edge can be rounded by half a hundredth in pdfinfo's output.
    # Add a whole hundredth to the measured distance, then round up to pixels.
    denominator = 72 * 100
    scaled = (hundredths_of_a_point + 1) * PDF_RENDER_DPI
    return (scaled + denominator - 1) // denominator


def _pdf_pages(data):
    """Bound the pages Poppler enumerates for the matching pdftoppm profile."""
    if not re.match(rb"%PDF-(?:1\.[0-7]|2\.0)[\r\n]", data) or not data.rstrip().endswith(b"%%EOF"):
        raise ValueError("PDF header or end marker is invalid.")

    output = _pdf_info(data)
    # Free-text metadata can contain newlines and fake fields. Poppler prints
    # its actual page count after metadata, then geometry through the footer.
    counts = list(re.finditer(rb"(?m)^Pages:[ \t]+([0-9]{1,9})\n", output))
    if not counts:
        raise ValueError("PDF page count could not be verified.")
    count = int(counts[-1][1])
    if not 1 <= count <= MAX_PAGES:
        raise ValueError("A PDF must contain between 1 and 10 pages.")
    geometry = re.fullmatch(
        rb"Encrypted:[ \t]+no\n((?:Page[ \t][^\n]*\n)+)"
        rb"File size:[ \t]+[0-9]+ bytes\nOptimized:[ \t]+(?:yes|no)\nPDF version:[ \t]+[0-9.]+\n"
        rb"(?:PDF subtype:[^\n]*\n(?:[ \t][^\n]*\n)*)?",
        output[counts[-1].end():],
    )
    if not geometry:
        raise ValueError("PDF is encrypted or page geometry could not be verified.")

    pages = []
    lines = geometry[1].splitlines()
    if len(lines) != 7 * count:
        raise ValueError("PDF page geometry is incomplete.")
    coordinate = rb"(-?[0-9]{1,8}\.[0-9]{2})"
    box_pattern = rb"[ \t]+".join([coordinate] * 4)
    total_pixels = 0
    for page in range(1, count + 1):
        prefix = rb"Page[ \t]+" + str(page).encode("ascii")
        rotation_line = lines[2 * (page - 1) + 1]
        media_line = lines[2 * count + 5 * (page - 1)]
        rotation = re.fullmatch(prefix + rb" rot:[ \t]+(0|90|180|270)", rotation_line)
        media = re.fullmatch(prefix + rb" MediaBox:[ \t]+" + box_pattern, media_line)
        if not rotation or not media:
            raise ValueError("PDF MediaBox or page rotation could not be verified.")
        x0, y0, x1, y1 = [int(value.replace(b".", b"")) for value in media.groups()]
        if x1 <= x0 or y1 <= y0:
            raise ValueError("PDF page dimensions could not be verified.")
        width = _rendered_edge_upper_bound(x1 - x0)
        height = _rendered_edge_upper_bound(y1 - y0)
        angle = int(rotation[1])
        if angle in (90, 270):
            width, height = height, width
        _check_pixels(width, height)
        total_pixels += width * height
        if total_pixels > MAX_JOB_PIXELS:
            raise ValueError("PDF exceeds the 60 megapixel limit for the full job.")
        pages.append({
            "page": page, "width_px_upper_bound": width, "height_px_upper_bound": height,
            "rotation_degrees": angle,
        })
    return pages


def inspect_upload(data: bytes, mime: str) -> dict:
    """Validate an original before storage and return local preflight metadata."""
    if not isinstance(data, bytes) or not data or len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Upload must be nonempty and no larger than 20 MiB.")
    if not isinstance(mime, str) or mime not in _MAGIC or not data.startswith(_MAGIC[mime]):
        raise ValueError("Upload must be a PDF, PNG or JPEG matching its declared MIME type.")

    pdf = mime == "application/pdf"
    metadata = {
        "sha256": hashlib.sha256(data).hexdigest(),
        "mime": mime,
        "pages": _pdf_pages(data) if pdf else [_image_page(data, mime)],
        "evidence_status": "NOT_EXTRACTED",
    }
    if pdf:
        metadata["render_profile"] = {"renderer": "pdftoppm", "dpi": PDF_RENDER_DPI, "box": "MediaBox"}
    return metadata


if __name__ == "__main__":
    # The upload process runs Pillow here so it can stop a stalled native decode.
    import resource

    for limit, value in (
        (resource.RLIMIT_AS, _PARSER_MEMORY_LIMIT),
        (resource.RLIMIT_CPU, _PARSER_CPU_SECONDS),
        (resource.RLIMIT_FSIZE, _PARSER_OUTPUT_LIMIT),
        (resource.RLIMIT_CORE, 0),
    ):
        resource.setrlimit(limit, (value, value))
    try:
        print(_read_image(sys.stdin.buffer.read(MAX_UPLOAD_BYTES), sys.argv[1]))
    except ValueError:
        raise SystemExit(1) from None
