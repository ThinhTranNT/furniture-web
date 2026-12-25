"""Turn an uploaded file into a clean photo, trusting nothing the browser said about it."""
import io
import logging
import threading
import warnings

from PIL import Image, ImageCms, ImageOps

logger = logging.getLogger("photo_file")

# The same limit as frontend/lib/photo-files.mjs; Caddy refuses bodies over 2 MB.
MAX_PHOTO_BYTES = 1_800_000
# The browser sends at most 2000 x 2000. Checked before decoding, so a tiny file cannot fill the memory.
MAX_PHOTO_PIXELS = 16_000_000
MAX_SIDE = 2000

TOO_LARGE = "Ảnh quá lớn (tối đa 1,8 MB sau khi thu nhỏ)."
HEIC = "Chưa nhận ảnh HEIC của iPhone. Hãy đổi sang JPG rồi tải lại."
_HEIC_BRANDS = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1"}
# Decoding is heavy: do at most two photos at a time, whatever the number of requests.
_slots = threading.BoundedSemaphore(2)


class PhotoFileError(Exception):
    """A message the shop owner can act on."""


def _to_srgb(image: Image.Image) -> Image.Image:
    """Phones use wider colour profiles; removing one without converting would dull the colours."""
    profile = image.info.get("icc_profile")
    if not profile or image.mode not in {"RGB", "RGBA", "CMYK", "L"}:
        return image
    try:
        return ImageCms.profileToProfile(
            image,
            ImageCms.ImageCmsProfile(io.BytesIO(profile)),
            ImageCms.createProfile("sRGB"),
            outputMode="RGBA" if image.mode == "RGBA" else "RGB",
        )
    except (ImageCms.PyCMSError, OSError, ValueError):
        return image


def _encode(content: bytes) -> tuple[bytes, str, str]:
    with Image.open(io.BytesIO(content), formats=("JPEG", "PNG", "WEBP")) as source:
        width, height = source.size
        if width * height > MAX_PHOTO_PIXELS:
            raise PhotoFileError(f"Ảnh có kích thước quá lớn ({width} × {height} điểm ảnh).")
        source.load()
        image = _to_srgb(ImageOps.exif_transpose(source))
    image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)

    transparent = image.has_transparency_data
    image = image.convert("RGBA" if transparent else "RGB")
    if transparent and image.getchannel("A").getextrema()[0] == 255:
        transparent, image = False, image.convert("RGB")
    # Copy only the pixels: location, camera data and comments stay behind.
    clean = Image.new(image.mode, image.size)
    clean.paste(image)
    output = io.BytesIO()
    if transparent:
        clean.save(output, "WEBP", quality=88)
        return output.getvalue(), "webp", "image/webp"
    clean.save(output, "JPEG", quality=88, optimize=True, progressive=True)
    return output.getvalue(), "jpg", "image/jpeg"


def clean_photo(content: bytes) -> tuple[bytes, str, str]:
    """Return (bytes, extension, content type) of a re-encoded photo."""
    if not content:
        raise PhotoFileError("File ảnh trống.")
    if len(content) > MAX_PHOTO_BYTES:
        raise PhotoFileError(TOO_LARGE)
    if content[4:8] == b"ftyp" and content[8:12] in _HEIC_BRANDS:
        raise PhotoFileError(HEIC)
    with _slots, warnings.catch_warnings():
        warnings.simplefilter("ignore", Image.DecompressionBombWarning)
        try:
            return _encode(content)
        except PhotoFileError:
            raise
        except Image.DecompressionBombError as exc:
            raise PhotoFileError("Ảnh có kích thước quá lớn.") from exc
        except Exception as exc:  # A hostile or damaged file can fail anywhere inside the decoders.
            logger.info("Refused a photo: %s", type(exc).__name__)
            raise PhotoFileError("Không đọc được ảnh. Chỉ nhận ảnh JPG, PNG hoặc WebP còn nguyên vẹn.") from exc
