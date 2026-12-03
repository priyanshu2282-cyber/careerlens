"""One short-lived child per upload. This module also runs directly as a script."""
import json
import sys


def main():
    if sys.platform == "linux":
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
        resource.setrlimit(resource.RLIMIT_AS, (800 * 1024**2, 800 * 1024**2))
    import pymupdf
    data = sys.stdin.buffer.read(5 * 1024**2 + 1)
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        if doc.needs_pass:
            return {"error": "Password protected PDF", "status": 400}
        if len(doc) > 10:
            return {"error": "Maximum 10 pages allowed", "status": 400}
        pages = []
        length = 0
        for idx, page in enumerate(doc):
            value = page.get_text(sort=True).strip()
            length += len(value) + (2 if idx else 0)
            if length > 30000:
                return {"error": "Resume text is too long", "status": 422}
            pages.append({"page": idx + 1, "text": value})
    return {"pages": pages}


if __name__ == "__main__":
    # Keep stdout exclusively for the JSON response even if MuPDF emits diagnostics.
    import os
    output = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)
    try:
        result = main()
    except Exception:
        result = {"error": "Unable to read PDF", "status": 400}
    json.dump(result, output)
    output.close()
