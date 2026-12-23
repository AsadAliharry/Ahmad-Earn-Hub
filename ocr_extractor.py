import re
from typing import List, Tuple
from PIL import Image, ImageOps
import pytesseract


EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")


def extract_text_from_image(uploaded_file) -> str:
    img = Image.open(uploaded_file).convert("L")
    img = ImageOps.autocontrast(img)
    return pytesseract.image_to_string(img)


def parse_account_lines(raw_text: str) -> List[Tuple[str, str]]:
    """
    email:password | email|password | sirf email ko parse karta hai.
    """
    results = []
    seen = set()
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        match = EMAIL_REGEX.search(line)
        if not match:
            continue
        em = match.group(0).lower()
        pw = ""
        for sep in [":", "|", ",", ";", "\t", " "]:
            if sep in line:
                parts = [p.strip() for p in line.split(sep, 1)]
                if parts[0].lower() == em and len(parts) > 1:
                    pw = parts[1]
                    break
        if em not in seen:
            seen.add(em)
            results.append((em, pw))
    return results


def extract_emails_only(raw_text: str) -> List[str]:
    return [em for em, _ in parse_account_lines(raw_text)]
